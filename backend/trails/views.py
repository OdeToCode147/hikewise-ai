import json

from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.db.models import GeometryField
from django.db.models import Func
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .fire_history import get_fire_history
from .models import Trail

# About 10 m. Too small to see on the map, but it makes the list much smaller.
LIST_SIMPLIFY_DEGREES = 0.0001
COORDINATE_DECIMALS = 5  # about 1 m


class SimplifyLines(Func):
    """Simplify a trail. ST_Multi matters: without it, PostGIS returns walks
    made of one line as a different shape type from the rest."""

    template = "ST_Multi(ST_SimplifyPreserveTopology(%(expressions)s))"
    output_field = GeometryField(srid=4326)


@api_view(["GET"])
def trail_list(request):
    """Every walk as GeoJSON, ready to draw on the map."""
    trails = Trail.objects.annotate(
        line=AsGeoJSON(
            SimplifyLines("geometry", LIST_SIMPLIFY_DEGREES), precision=COORDINATE_DECIMALS
        )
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
                    "closure_status": trail.closure_status,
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
def trail_detail(request, source_id):
    """Official facts about one walk. Satya is writing this one.

    The tests in tests/test_trail_detail.py describe what it should return.
    """
    return Response({"detail": "Not built yet."}, status=501)
