"""Answers 'which fires have crossed this walk?'"""

from django.db import connection

# The source rates fire edges within 25 m as "high" accuracy, so a smaller
# overlap may only be a drawing error.
MINIMUM_OVERLAP_M = 25


def get_fire_history(trail):
    """List each fire once, newest first.

    Shapes that share a fire_key are pieces of one fire, so they are merged
    before measuring. This stops a burn mapped in 100 pieces counting 100 times.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT MAX(fire.name),
                   fire.fire_type,
                   MAX(fire.treatment),
                   fire.season,
                   MIN(fire.start_date),
                   SUM(fire.area_ha),
                   ST_Length(
                       ST_Intersection(
                           trail.geometry, ST_Union(fire.geometry)
                       )::geography
                   )
            FROM trails_trailfire AS crossing
            JOIN trails_fire AS fire ON fire.id = crossing.fire_id
            JOIN trails_trail AS trail ON trail.id = crossing.trail_id
            WHERE trail.id = %s
            GROUP BY trail.id,
                     fire.fire_type,
                     fire.season,
                     COALESCE(NULLIF(fire.fire_key, ''), fire.source_id)
            ORDER BY fire.season DESC, MAX(fire.name)
            """,
            [trail.id],
        )
        rows = cursor.fetchall()

    return [
        {
            "name": name or None,
            "type": fire_type,
            "treatment": treatment or None,
            "season": season,
            "start_date": start_date,
            "area_ha": round(area_ha, 1),
            "overlap_m": round(overlap_m),
            "overlap_percent": round(100 * overlap_m / trail.mapped_length_m, 1),
        }
        for name, fire_type, treatment, season, start_date, area_ha, overlap_m in rows
        if overlap_m >= MINIMUM_OVERLAP_M
    ]
