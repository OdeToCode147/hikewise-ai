import gzip
import json
from datetime import date
from pathlib import Path

import pytest
from django.utils import timezone

from trails import sources
from trails.fire_history import get_fire_history
from trails.loading import load_all
from trails.models import Fire, Trail

BEERIPMO = Path(__file__).parent / "data" / "beeripmo.json.gz"

# A straight walk running east for 0.1 degrees, which is about 8.8 km at 37.5°S.
WALK_LINE = [[145.0, -37.5], [145.1, -37.5]]


def load(walks, fires):
    return load_all(walks, fires, sources.WALKS, sources.FIRES, timezone.now())


@pytest.fixture
def beeripmo():
    with gzip.open(BEERIPMO, "rt", encoding="utf-8") as file:
        return json.load(file)


@pytest.fixture
def make_walk(beeripmo):
    properties = beeripmo["walks"][0]["properties"]

    def make(serial_no="1", name="Test Walk"):
        return {
            "geometry": {"type": "MultiLineString", "coordinates": [WALK_LINE]},
            "properties": {**properties, "serial_no": serial_no, "name": name},
        }

    return make


def make_fire(source_id, west, east, south=-37.6, north=-37.4, **properties):
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {
        "id": source_id,
        "geometry": {"type": "MultiPolygon", "coordinates": [[ring]]},
        "properties": {
            "firekey": " ",
            "name": "Test Fire",
            "firetype": "Bushfire",
            "treatment_type": None,
            "season": 2024,
            "start_date_int": 20240222,
            "area_ha": 10.0,
            **properties,
        },
    }


@pytest.mark.django_db
def test_beeripmo_walk_shows_its_five_real_fires(beeripmo):
    load(beeripmo["walks"], beeripmo["fires"])
    trail = Trail.objects.get(name="Beeripmo Walk")

    history = get_fire_history(trail)

    assert [(fire["season"], fire["type"]) for fire in history] == [
        (2024, "bushfire"),
        (2010, "bushfire"),
        (1994, "burn"),
        (1989, "burn"),
        (1985, "burn"),
    ]
    assert history[0]["overlap_percent"] == 100.0


@pytest.mark.django_db
def test_overlap_is_measured_in_real_metres(make_walk):
    load([make_walk()], [make_fire("a", 145.0, 145.05)])
    trail = Trail.objects.get()

    assert trail.mapped_length_m == pytest.approx(8843, abs=10)
    fire = get_fire_history(trail)[0]
    assert fire["overlap_m"] == pytest.approx(4421, abs=10)
    assert fire["overlap_percent"] == pytest.approx(50, abs=0.5)


@pytest.mark.django_db
def test_pieces_of_one_fire_count_once_without_double_counting(make_walk):
    pieces = [
        make_fire("a", 145.00, 145.05, firekey="K1"),
        make_fire("b", 145.03, 145.08, firekey="K1"),  # overlaps the first piece
    ]
    load([make_walk()], pieces)

    history = get_fire_history(Trail.objects.get())

    assert len(history) == 1
    assert history[0]["overlap_percent"] == pytest.approx(80, abs=0.5)


@pytest.mark.django_db
def test_fires_without_a_key_stay_separate(make_walk):
    load(
        [make_walk()],
        [make_fire("a", 145.00, 145.02), make_fire("b", 145.05, 145.07)],
    )

    assert len(get_fire_history(Trail.objects.get())) == 2


@pytest.mark.django_db
def test_nearby_and_barely_touching_fires_are_left_out(make_walk):
    nearby = make_fire("near", 145.0, 145.1, south=-37.49, north=-37.48)
    sliver = make_fire("sliver", 145.0, 145.0001)  # about 9 m of track
    load([make_walk()], [nearby, sliver])

    assert get_fire_history(Trail.objects.get()) == []


@pytest.mark.django_db
def test_self_crossing_fire_outline_is_repaired(make_walk):
    fire = make_fire("bowtie", 145.0, 145.05)
    fire["geometry"]["coordinates"] = [
        [[[145.0, -37.6], [145.05, -37.4], [145.05, -37.6], [145.0, -37.4], [145.0, -37.6]]]
    ]

    result = load([make_walk()], [fire])

    assert result["repaired_shapes"] == 1
    assert Fire.objects.get().geometry.valid


@pytest.mark.django_db
def test_walk_dropped_by_the_source_is_kept_and_flagged(make_walk):
    load([make_walk("1", "Moved Walk"), make_walk("2", "Current Walk")], [])
    load([make_walk("2", "Current Walk")], [])

    assert Trail.objects.get(name="Moved Walk").in_latest_source is False
    assert Trail.objects.get(name="Current Walk").in_latest_source is True


@pytest.mark.django_db
def test_failed_load_keeps_the_old_data(make_walk):
    load([make_walk()], [make_fire("a", 145.0, 145.05)])
    broken = make_fire("b", 145.0, 145.05)
    del broken["properties"]["season"]

    with pytest.raises(KeyError):
        load([make_walk()], [broken])

    assert Fire.objects.get().source_id == "a"


@pytest.mark.django_db
def test_closure_notice_is_copied_not_interpreted(make_walk):
    walk = make_walk()
    walk["properties"].update(
        clos_stat="FULL CLOSURE", clos_start=None, clos_open="2025-09-18T14:00:00Z"
    )
    load([walk], [])

    trail = Trail.objects.get()
    assert trail.closure_status == "FULL CLOSURE"
    assert trail.closure_expected_end == date(2025, 9, 19)
