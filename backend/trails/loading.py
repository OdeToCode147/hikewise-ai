"""Loads downloaded files into PostGIS and works out which fires cross which walks."""

import json

from django.contrib.gis.geos import GEOSGeometry, MultiLineString, MultiPolygon
from django.db import connection, transaction

from .cleaning import fire_fields, trail_fields
from .models import Dataset, Fire, Trail, TrailFire, TrailSection
from .sections import split_by_last_fire


def to_multi(geometry, single_type, multi_class):
    shape = GEOSGeometry(json.dumps(geometry), srid=4326)
    if shape.geom_type == single_type:
        shape = multi_class(shape, srid=4326)
    return shape


def save_dataset(source, fetched_at):
    dataset, _ = Dataset.objects.update_or_create(
        key=source["key"],
        defaults={
            "title": source["title"],
            "source_url": source["source_url"],
            "licence": source["licence"],
            "attribution": source["attribution"],
            "fetched_at": fetched_at,
        },
    )
    return dataset


def load_walks(features, dataset):
    Trail.objects.update(in_latest_source=False)
    for feature in features:
        Trail.objects.update_or_create(
            source_id=feature["properties"]["serial_no"],
            defaults={
                "dataset": dataset,
                "in_latest_source": True,
                "geometry": to_multi(feature["geometry"], "LineString", MultiLineString),
                "mapped_length_m": 0,
                **trail_fields(feature["properties"]),
            },
        )
    with connection.cursor() as cursor:
        # ::geography measures real metres on the ground instead of degrees.
        # ST_UnaryUnion counts track that is mapped out and back only once. Fire
        # overlaps are measured the same way, so percentages can reach 100.
        cursor.execute(
            """
            UPDATE trails_trail
            SET mapped_length_m = ST_Length(ST_UnaryUnion(geometry)::geography)
            """
        )


def load_fires(features, dataset):
    # Source IDs can change between releases, so replace every fire.
    Fire.objects.all().delete()
    Fire.objects.bulk_create(
        [
            Fire(
                dataset=dataset,
                source_id=feature["id"],
                geometry=to_multi(feature["geometry"], "Polygon", MultiPolygon),
                **fire_fields(feature["properties"]),
            )
            for feature in features
        ],
        batch_size=200,
    )
    with connection.cursor() as cursor:
        # Some outlines cross over themselves, which makes overlap checks fail.
        # 3 means "keep only the areas" after the repair.
        cursor.execute(
            """
            UPDATE trails_fire
            SET geometry = ST_Multi(ST_CollectionExtract(ST_MakeValid(geometry), 3))
            WHERE NOT ST_IsValid(geometry)
            """
        )
        return cursor.rowcount


def match_fires():
    """Record every fire shape that covers part of a walk, measured in metres."""
    TrailFire.objects.all().delete()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO trails_trailfire (trail_id, fire_id, overlap_m)
            SELECT trail_id, fire_id, overlap_m
            FROM (
                SELECT trail.id AS trail_id,
                       fire.id AS fire_id,
                       ST_Length(
                           ST_Intersection(
                               ST_UnaryUnion(trail.geometry), fire.geometry
                           )::geography
                       ) AS overlap_m
                FROM trails_trail AS trail
                JOIN trails_fire AS fire
                  ON ST_Intersects(trail.geometry, fire.geometry)
            ) AS crossings
            WHERE overlap_m > 0
            """
        )
        return cursor.rowcount


def split_walks():
    """Done once here, because it is too slow to repeat on every page load."""
    TrailSection.objects.all().delete()
    for trail in Trail.objects.all():
        TrailSection.objects.bulk_create(split_by_last_fire(trail))


@transaction.atomic
def load_all(walks, fires, walks_source, fires_source, fetched_at):
    """Load everything or nothing, so a failure never leaves half the data."""
    load_walks(walks, save_dataset(walks_source, fetched_at))
    repaired = load_fires(fires, save_dataset(fires_source, fetched_at))
    crossings = match_fires()
    split_walks()
    return {"repaired_shapes": repaired, "crossings": crossings}
