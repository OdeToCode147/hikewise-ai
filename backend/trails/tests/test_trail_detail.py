"""What GET /api/trails/<id>/ should return.

Satya: write trail_detail in views.py, then delete the pytestmark line.
"""

import pytest

from trails.models import Trail

pytestmark = pytest.mark.skip(reason="trail_detail is not written yet")

URL = "/api/trails/2250/"


@pytest.mark.django_db
def test_returns_the_official_facts(client, loaded_beeripmo):
    body = client.get(URL).json()

    assert body["name"] == "Beeripmo Walk"
    assert body["experience"] == "Bushwalking experience recommended"
    assert body["gradient"] == "Short steep hills"
    assert body["walk_description"].startswith("Rewarding two day walk")


@pytest.mark.django_db
def test_no_notice_is_null_so_nobody_reads_it_as_open(client, loaded_beeripmo):
    assert client.get(URL).json()["closure"] is None


@pytest.mark.django_db
def test_closure_notice_keeps_the_source_wording_and_dates(client, loaded_beeripmo):
    Trail.objects.update(
        closure_status="FULL CLOSURE",
        closure_description="Closed for repairs.",
        closure_start="2024-07-09",
        closure_expected_end="2025-09-19",
    )

    assert client.get(URL).json()["closure"] == {
        "status": "FULL CLOSURE",
        "description": "Closed for repairs.",
        "start": "2024-07-09",
        "expected_end": "2025-09-19",
    }


@pytest.mark.django_db
def test_says_where_the_facts_came_from(client, loaded_beeripmo):
    source = client.get(URL).json()["source"]

    assert source["title"] == "Recreation Tracks"
    assert source["url"].startswith("https://discover.data.vic.gov.au/")
    assert source["licence"] == "CC BY 4.0"
    assert source["fetched_at"]


@pytest.mark.django_db
def test_unknown_walk_is_not_found(client):
    assert client.get("/api/trails/nope/").status_code == 404
