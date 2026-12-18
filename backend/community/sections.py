"""Works out which 1 km section of a walk a photo belongs to."""

import math

from django.contrib.gis.geos import LineString, MultiLineString

SECTION_M = 1000
# Further than this, the photo was not taken on the walk.
MAX_DISTANCE_M = 1000
# Victoria's official map grid. It measures in metres.
VICGRID = 3111


def place_on_walk(trail, point):
    """Return (metres from the walk, section number)."""
    spot = point.transform(VICGRID, clone=True)
    nearest = (math.inf, 0)
    metres_before = 0
    for piece in in_walking_order(trail.geometry.transform(VICGRID, clone=True)):
        # Rounded, so that where pieces meet, the lowest section always wins.
        metres_away = round(piece.distance(spot), 2)
        nearest = min(nearest, (metres_away, metres_before + piece.project(spot)))
        metres_before += piece.length
    metres_away, metres_along = nearest
    return metres_away, min(int(metres_along // SECTION_M) + 1, section_count(trail))


def section_count(trail):
    return max(1, -(-int(trail.mapped_length_m) // SECTION_M))  # rounds up


def in_walking_order(walk):
    """Join the pieces of a walk where they meet, and order them as you would walk them.

    The map data lists pieces in any order and direction. We begin where the official
    line begins and always go on to the nearest piece left. Numbers can still jump at a
    side track, because you have to walk back from it.
    """
    here = walk[0][0]
    joined = walk.unary_union.merged
    left = list(joined) if isinstance(joined, MultiLineString) else [joined]
    ordered = []
    while left:
        options = [
            (path, piece) for piece in left for path in ways_to_walk(piece, here)
        ]
        # When pieces are equally near, loops go first, because they bring you back
        # here. Then the shortest, because it is often a side track.
        path, piece = min(
            options,
            key=lambda option: (
                round(math.dist(here, option[0][0]), 2),
                not option[1].closed,
                round(option[1].length, 2),
                option[0],
            ),
        )
        left.remove(piece)
        ordered.append(LineString(path, srid=walk.srid))
        here = path[-1]
    return ordered


def ways_to_walk(piece, here):
    """A piece can be walked in two directions. A loop can also start anywhere."""
    path = list(piece.coords)
    if piece.closed:
        start = min(range(len(path) - 1), key=lambda i: math.dist(here, path[i]))
        path = path[start:-1] + path[: start + 1]
    return [path, path[::-1]]
