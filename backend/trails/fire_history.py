"""Answers 'which fires have crossed this walk?'"""

import json

from django.db import connection

# The source rates fire edges within 25 m as "high" accuracy, so a smaller
# overlap may only be a drawing error.
MINIMUM_OVERLAP_M = 25

# About 50 m. Used only to draw fire shapes. Measuring always uses full detail.
FIRE_SIMPLIFY_DEGREES = 0.0005
COORDINATE_DECIMALS = 5

# Shapes that share a fire_key are pieces of one fire, so they are merged before
# measuring. This stops a burn mapped in 100 pieces counting 100 times.
FIRES_ON_ONE_TRAIL = """
    track AS (
        -- ST_UnaryUnion keeps one copy of track that is mapped out and back.
        SELECT ST_UnaryUnion(geometry) AS line
        FROM trails_trail WHERE id = %(trail_id)s
    ),
    merged AS (
        SELECT MIN(fire.source_id) AS id,
               MAX(fire.name) AS name,
               fire.fire_type AS type,
               MAX(fire.treatment) AS treatment,
               fire.season,
               MIN(fire.start_date) AS start_date,
               SUM(fire.area_ha) AS area_ha,
               ST_Union(fire.geometry) AS area
        FROM trails_trailfire AS crossing
        JOIN trails_fire AS fire ON fire.id = crossing.fire_id
        WHERE crossing.trail_id = %(trail_id)s
        GROUP BY fire.fire_type,
                 fire.season,
                 COALESCE(NULLIF(fire.fire_key, ''), fire.source_id)
    ),
    crossed AS (
        SELECT merged.*,
               -- 2 means "keep only the lines"
               ST_CollectionExtract(
                   ST_Intersection(track.line, merged.area), 2
               ) AS burnt_track
        FROM merged, track
    ),
    fires AS (
        SELECT * FROM (
            SELECT *, ST_Length(burnt_track::geography) AS overlap_m FROM crossed
        ) AS measured
        WHERE overlap_m >= %(minimum_overlap_m)s
    )
"""


def get_fire_history(trail, with_shapes=False):
    """List each fire once, newest first."""
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            WITH {FIRES_ON_ONE_TRAIL}
            SELECT id, name, type, treatment, season, start_date, area_ha, overlap_m,
                   CASE WHEN %(with_shapes)s THEN ST_AsGeoJSON(
                       ST_SimplifyPreserveTopology(area, %(tolerance)s), %(decimals)s
                   ) END AS area,
                   CASE WHEN %(with_shapes)s THEN ST_AsGeoJSON(
                       burnt_track, %(decimals)s
                   ) END AS burnt_track
            FROM fires
            ORDER BY season DESC, name, id
            """,
            {
                "trail_id": trail.id,
                "minimum_overlap_m": MINIMUM_OVERLAP_M,
                "with_shapes": with_shapes,
                "tolerance": FIRE_SIMPLIFY_DEGREES,
                "decimals": COORDINATE_DECIMALS,
            },
        )
        columns = [column.name for column in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

    history = []
    for row in rows:
        fire = {
            "id": row["id"],
            "name": row["name"] or None,
            "type": row["type"],
            "treatment": row["treatment"] or None,
            "season": row["season"],
            "start_date": row["start_date"],
            "area_ha": round(row["area_ha"], 1),
            "overlap_m": round(row["overlap_m"]),
            "overlap_percent": round(
                100 * row["overlap_m"] / trail.mapped_length_m, 1
            ),
        }
        if with_shapes:
            fire["area"] = json.loads(row["area"])
            fire["burnt_track"] = json.loads(row["burnt_track"])
        history.append(fire)
    return history
