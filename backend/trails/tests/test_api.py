import pytest

from .conftest import load

BEERIPMO_ID = "2250"


@pytest.mark.django_db
def test_trail_list_is_geojson_for_the_map(client, loaded_beeripmo):
    body = client.get("/api/trails/").json()

    assert body["type"] == "FeatureCollection"
    [walk] = body["features"]
    assert walk["geometry"]["type"] == "MultiLineString"
    assert walk["properties"]["id"] == BEERIPMO_ID
    assert walk["properties"]["name"] == "Beeripmo Walk"
    assert walk["properties"]["stated_distance_km"] == 21


@pytest.mark.django_db
def test_walk_made_of_one_line_keeps_its_shape_type_and_start(client, make_walk):
    load([make_walk()], [])

    [walk] = client.get("/api/trails/").json()["features"]

    assert walk["geometry"]["type"] == "MultiLineString"
    assert walk["properties"]["start"] == [145.0, -37.5]


@pytest.mark.django_db
def test_fires_come_with_shapes_to_draw(client, loaded_beeripmo):
    body = client.get(f"/api/trails/{BEERIPMO_ID}/fires/").json()

    assert [fire["season"] for fire in body["fires"]] == [2024, 2010, 1994, 1989, 1985]
    newest = body["fires"][0]
    assert newest["area"]["type"] in ("Polygon", "MultiPolygon")
    assert newest["burnt_track"]["type"] in ("LineString", "MultiLineString")


@pytest.mark.django_db
def test_simplified_shapes_do_not_change_the_measurements(client, loaded_beeripmo):
    from trails.fire_history import get_fire_history
    from trails.models import Trail

    plain = get_fire_history(Trail.objects.get())
    with_shapes = client.get(f"/api/trails/{BEERIPMO_ID}/fires/").json()["fires"]

    assert [fire["overlap_m"] for fire in plain] == [
        fire["overlap_m"] for fire in with_shapes
    ]


@pytest.mark.django_db
def test_statewide_fires_are_drawn_oldest_first(client, loaded_beeripmo):
    features = client.get("/api/fires/").json()["features"]

    seasons = [fire["properties"]["season"] for fire in features]
    assert seasons == sorted(seasons)
    assert seasons[-1] == 2024


@pytest.mark.django_db
def test_unknown_walk_is_not_found(client):
    assert client.get("/api/trails/nope/fires/").status_code == 404
