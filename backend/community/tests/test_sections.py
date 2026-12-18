from django.contrib.gis.geos import LineString, MultiLineString, Point

from community.sections import VICGRID, in_walking_order, place_on_walk
from trails.models import Trail

X, Y = 2_400_000, 2_500_000  # somewhere in Victoria, in metres


def line(*points):
    return [(X + x, Y + y) for x, y in points]


def walk(*lines):
    return MultiLineString([LineString(path) for path in lines], srid=VICGRID)


def trail(*lines):
    """A walk that has not been saved, because only its shape matters here."""
    shape = walk(*lines)
    return Trail(
        geometry=shape.transform(4326, clone=True),
        mapped_length_m=shape.unary_union.length,
    )


def section(trail, x, y):
    spot = Point(X + x, Y + y, srid=VICGRID).transform(4326, clone=True)
    return place_on_walk(trail, spot)[1]


# A 6 km walk with a short side track at 3 km, stored out of order and partly backwards.
MIXED_UP = [
    line((0, 0), (3000, 0)),
    line((6000, 0), (3000, 0)),
    line((3000, 100), (3000, 0)),
]


def test_numbers_follow_the_walk_whatever_order_it_is_stored_in():
    mixed_up = trail(*MIXED_UP)

    assert [section(mixed_up, x, 0) for x in (500, 1500, 2500)] == [1, 2, 3]
    assert [section(mixed_up, x, 0) for x in (3500, 4500, 5500)] == [4, 5, 6]


def test_order_of_the_other_pieces_does_not_matter():
    first, *others = MIXED_UP

    one, other = trail(first, *others), trail(first, *others[::-1])

    for x in range(0, 6000, 250):
        assert section(one, x, 0) == section(other, x, 0)


def test_a_loop_starts_where_the_official_line_starts():
    loop = trail(line((0, 0), (1500, 0), (1500, 1500), (0, 1500), (0, 0)))

    start, end = section(loop, 100, 0), section(loop, 0, 100)
    assert {start, end} == {1, 6}


def test_a_loop_is_walked_before_the_path_that_leaves_it():
    path, loop = line((0, 0), (-500, 0)), line((0, 0), (900, 0), (900, 900), (0, 0))

    pieces = in_walking_order(walk(path, loop))

    assert [piece.closed for piece in pieces] == [True, False]


def test_separate_pieces_are_walked_from_the_nearest_end():
    far, near = line((9000, 0), (8000, 0)), line((2000, 0), (3000, 0))

    pieces = in_walking_order(walk(line((0, 0), (1000, 0)), far, near))

    assert [piece[0][0] - X for piece in pieces] == [0, 2000, 8000]


def test_distance_is_in_metres():
    straight = trail(line((0, 0), (2000, 0)))
    spot = Point(X + 500, Y + 40, srid=VICGRID).transform(4326, clone=True)

    assert place_on_walk(straight, spot) == (40, 1)
