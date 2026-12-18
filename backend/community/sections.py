"""Works out which 1 km section of a walk a photo belongs to."""

from django.db import connection

SECTION_M = 1000
# Further than this, the photo was not taken on the walk.
MAX_DISTANCE_M = 1000


def place_on_walk(trail, point):
    """Return (metres from the walk, section number)."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            WITH walk AS (
                -- Joins the pieces of the walk where they meet.
                SELECT (ST_Dump(ST_LineMerge(ST_UnaryUnion(geometry)))).*
                FROM trails_trail WHERE id = %(trail_id)s
            ),
            pieces AS (
                SELECT geom,
                       COALESCE(SUM(ST_Length(geom::geography)) OVER (
                           ORDER BY path ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
                       ), 0) AS metres_before
                FROM walk
            ),
            photo AS (
                SELECT ST_SetSRID(ST_MakePoint(%(longitude)s, %(latitude)s), 4326) AS spot
            )
            SELECT ST_Distance(geom::geography, spot::geography) AS metres_away,
                   metres_before
                       + ST_LineLocatePoint(geom, spot) * ST_Length(geom::geography)
            FROM pieces, photo
            ORDER BY metres_away
            LIMIT 1
            """,
            {"trail_id": trail.id, "longitude": point.x, "latitude": point.y},
        )
        metres_away, metres_along = cursor.fetchone()
    last = section_count(trail)
    return metres_away, min(int(metres_along // SECTION_M) + 1, last)


def section_count(trail):
    return max(1, -(-int(trail.mapped_length_m) // SECTION_M))  # rounds up
