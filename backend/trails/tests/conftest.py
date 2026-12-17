import gzip
import json
from pathlib import Path

import pytest
from django.utils import timezone

from trails import sources
from trails.loading import load_all

BEERIPMO = Path(__file__).parent / "data" / "beeripmo.json.gz"

# A straight walk running east for 0.1 degrees, which is about 8.8 km at 37.5°S.
WALK_LINE = [[145.0, -37.5], [145.1, -37.5]]


def load(walks, fires):
    return load_all(walks, fires, sources.WALKS, sources.FIRES, timezone.now())


@pytest.fixture
def beeripmo():
    """The real Beeripmo Walk and the five real fires that crossed it."""
    with gzip.open(BEERIPMO, "rt", encoding="utf-8") as file:
        return json.load(file)


@pytest.fixture
def loaded_beeripmo(db, beeripmo):
    load(beeripmo["walks"], beeripmo["fires"])


@pytest.fixture
def make_walk(beeripmo):
    properties = beeripmo["walks"][0]["properties"]

    def make(serial_no="1", name="Test Walk"):
        return {
            "geometry": {"type": "MultiLineString", "coordinates": [WALK_LINE]},
            "properties": {**properties, "serial_no": serial_no, "name": name},
        }

    return make
