import json
from xml.etree import ElementTree

from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.db.models import GeometryField
from django.db.models import Func, OuterRef, Subquery
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .fire_history import get_fire_history
from .models import Fire, Trail, TrailSection

# About 10 m. Too small to see on the map, but it makes the list much smaller.
LIST_SIMPLIFY_DEGREES = 0.0001
COORDINATE_DECIMALS = 5  # about 1 m

# About 200 m. The statewide view only needs rough fire shapes.
FIRE_OVERVIEW_DEGREES = 0.002


class SimplifyLines(Func):
    """Simplify a trail. ST_Multi matters: without it, PostGIS returns walks
    made of one line as a different shape type from the rest."""

    template = "ST_Multi(ST_SimplifyPreserveTopology(%(expressions)s))"
    output_field = GeometryField(srid=4326)


@api_view(["GET"])
def trail_list(request):
    """Every walk as GeoJSON, ready to draw on the map."""
    # Sections are sorted newest first. A subquery, not Max(), because grouping
    # by shape can repeat a walk and loses the A to Z order.
    newest_section = TrailSection.objects.filter(trail=OuterRef("pk"))
    trails = Trail.objects.annotate(
        line=AsGeoJSON(
            SimplifyLines("geometry", LIST_SIMPLIFY_DEGREES), precision=COORDINATE_DECIMALS
        ),
        last_fire=Subquery(newest_section.values("last_burnt")[:1]),
    )
    features = []
    for trail in trails:
        line = json.loads(trail.line)
        features.append(
            {
                "type": "Feature",
                "geometry": line,
                "properties": {
                    "id": trail.source_id,
                    "name": trail.name,
                    "grade": trail.grade,
                    "stated_distance_km": trail.stated_distance_km,
                    "distance_basis": trail.distance_basis,
                    "duration": trail.duration,
                    "closure_status": trail.closure_status,
                    "last_fire": trail.last_fire,
                    "start": line["coordinates"][0][0],
                },
            }
        )
    return Response({"type": "FeatureCollection", "features": features})


@api_view(["GET"])
def trail_fires(request, source_id):
    """The fires that crossed one walk, with shapes for the map."""
    trail = get_object_or_404(Trail, source_id=source_id)
    return Response(
        {
            "mapped_length_m": round(trail.mapped_length_m),
            "fires": get_fire_history(trail, with_shapes=True),
        }
    )


@api_view(["GET"])
def section_list(request):
    """Every walk cut into sections by the season each part last burnt."""
    sections = TrailSection.objects.annotate(
        line=AsGeoJSON(
            SimplifyLines("geometry", LIST_SIMPLIFY_DEGREES), precision=COORDINATE_DECIMALS
        )
    ).values_list("trail__source_id", "last_burnt", "line")
    return Response(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": json.loads(line),
                    "properties": {"id": source_id, "last_burnt": last_burnt},
                }
                for source_id, last_burnt, line in sections
            ],
        }
    )


@api_view(["GET"])
def fire_list(request):
    """Rough shapes of every loaded fire, for the statewide view."""
    fires = Fire.objects.annotate(
        area=AsGeoJSON(
            Func(
                "geometry",
                FIRE_OVERVIEW_DEGREES,
                function="ST_Simplify",
                output_field=GeometryField(srid=4326),
            ),
            precision=3,
        )
    ).order_by("season")  # so the newest is drawn on top
    return Response(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": json.loads(area),
                    "properties": {"season": season},
                }
                for season, area in fires.values_list("season", "area")
                if area  # very small fires simplify to nothing
            ],
        }
    )


@api_view(["GET"])
def trail_detail(request, source_id):
    """Official facts about one walk, copied from the source and never judged."""
    trail = get_object_or_404(
        Trail.objects.select_related("dataset"), source_id=source_id
    )
    # None means "no notice in our copy". It must never be shown as "open".
    closure = None
    if trail.closure_status:
        closure = {
            "status": trail.closure_status,
            "description": trail.closure_description,
            "start": trail.closure_start,
            "expected_end": trail.closure_expected_end,
        }
    return Response(
        {
            "name": trail.name,
            "experience": trail.experience,
            "gradient": trail.gradient,
            "steps": trail.steps,
            "track_quality": trail.track_quality,
            "signage": trail.signage,
            "walk_description": trail.walk_description,
            "closure": closure,
            "source": {
                "title": trail.dataset.title,
                "url": trail.dataset.source_url,
                "licence": trail.dataset.licence,
                "fetched_at": trail.dataset.fetched_at,
            },
        }
    )


# A plain Django view, because Django REST Framework is for JSON.
@require_GET
def trail_gpx(request, source_id):
    """The full mapped line as a GPX file, for GPS apps and watches."""
    trail = get_object_or_404(
        Trail.objects.select_related("dataset"), source_id=source_id
    )
    gpx = ElementTree.Element(
        "gpx",
        version="1.1",
        creator="Hikewise",
        xmlns="http://www.topografix.com/GPX/1/1",
    )
    track = ElementTree.SubElement(gpx, "trk")
    ElementTree.SubElement(track, "name").text = trail.name
    ElementTree.SubElement(track, "desc").text = (
        f"{trail.dataset.attribution}. "
        "Mapped line only. It does not show closures or hazards."
    )
    for line in trail.geometry:
        segment = ElementTree.SubElement(track, "trkseg")
        for longitude, latitude, *_ in line:
            ElementTree.SubElement(
                segment, "trkpt", lat=f"{latitude:.6f}", lon=f"{longitude:.6f}"
            )
    response = HttpResponse(
        ElementTree.tostring(gpx, encoding="utf-8", xml_declaration=True),
        content_type="application/gpx+xml",
    )
    filename = slugify(trail.name) or "walk"
    response["Content-Disposition"] = f'attachment; filename="{filename}.gpx"'
    return response
