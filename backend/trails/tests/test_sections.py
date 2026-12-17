import pytest

from trails.models import Trail

from .conftest import load
from .test_loading import make_fire


def sections(trail):
    """Each section's share of the walk. The test walk is straight, so degrees work."""
    total = trail.geometry.length
    return {part.last_burnt: part.geometry.length / total for part in trail.sections.all()}


@pytest.mark.django_db
def test_newest_fire_wins_where_fires_overlap(make_walk):
    old = make_fire("old", 145.00, 145.06, season=1990)
    new = make_fire("new", 145.04, 145.08, season=2024)
    load([make_walk()], [old, new])

    assert sections(Trail.objects.get()) == {
        2024: pytest.approx(0.4),
        1990: pytest.approx(0.4),
        None: pytest.approx(0.2),
    }


@pytest.mark.django_db
def test_sections_cover_the_whole_walk(loaded_beeripmo):
    assert sum(sections(Trail.objects.get()).values()) == pytest.approx(1, abs=0.001)


@pytest.mark.django_db
def test_walk_with_no_fire_is_one_unburnt_section(make_walk):
    load([make_walk()], [])

    trail = Trail.objects.get()
    assert list(sections(trail)) == [None]


@pytest.mark.django_db
def test_sections_follow_the_same_cut_off_as_the_fire_list(make_walk):
    load([make_walk()], [make_fire("sliver", 145.0, 145.0001)])

    assert list(sections(Trail.objects.get())) == [None]


@pytest.mark.django_db
def test_each_walk_is_listed_once_in_order(client, make_walk):
    fires = [
        make_fire("old", 145.00, 145.03, season=1990),
        make_fire("new", 145.05, 145.08, season=2010),
    ]
    load([make_walk("1", "Wattle Walk"), make_walk("2", "Banksia Walk")], fires)

    walks = [
        walk["properties"] for walk in client.get("/api/trails/").json()["features"]
    ]
    assert [(walk["name"], walk["last_fire"]) for walk in walks] == [
        ("Banksia Walk", 2010),
        ("Wattle Walk", 2010),
    ]


@pytest.mark.django_db
def test_map_gets_sections_and_the_last_fire(client, loaded_beeripmo):
    body = client.get("/api/sections/").json()
    [walk] = client.get("/api/trails/").json()["features"]

    assert body["features"][0]["properties"]["id"] == "2250"
    assert body["features"][0]["properties"]["last_burnt"] == 2024
    assert body["features"][0]["geometry"]["type"] == "MultiLineString"
    assert walk["properties"]["last_fire"] == 2024
