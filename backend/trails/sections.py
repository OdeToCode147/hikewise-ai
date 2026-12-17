"""Cuts a walk into sections by the season each part last burnt."""

from django.db import connection

from .fire_history import FIRES_ON_ONE_TRAIL, MINIMUM_OVERLAP_M
from .models import TrailSection


def split_by_last_fire(trail):
    """Where fires overlap, the newest one wins, so each metre counts once."""
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            WITH {FIRES_ON_ONE_TRAIL},
            seasons AS (
                SELECT season, ST_Union(area) AS area FROM fires GROUP BY season
            ),
            pieces AS (
                SELECT this.season,
                       -- Subtract from the line, not from the area. Tracks often
                       -- run along the edge of a fire, and two areas that share
                       -- an edge would both claim that track.
                       ST_Difference(
                           ST_Intersection(track.line, this.area),
                           COALESCE(
                               (SELECT ST_Union(newer.area) FROM seasons AS newer
                                WHERE newer.season > this.season),
                               ST_GeomFromText('POLYGON EMPTY', 4326)
                           )
                       ) AS line
                FROM seasons AS this, track
                UNION ALL
                SELECT NULL,
                       ST_Difference(
                           track.line,
                           COALESCE(
                               (SELECT ST_Union(area) FROM seasons),
                               ST_GeomFromText('POLYGON EMPTY', 4326)
                           )
                       )
                FROM track
            )
            SELECT season,
                   -- 2 means "keep only the lines"
                   ST_AsEWKT(ST_Multi(ST_CollectionExtract(line, 2)))
            FROM pieces
            WHERE ST_Length(line::geography) > 0
            """,
            {"trail_id": trail.id, "minimum_overlap_m": MINIMUM_OVERLAP_M},
        )
        return [
            TrailSection(trail=trail, last_burnt=season, geometry=line)
            for season, line in cursor.fetchall()
        ]
