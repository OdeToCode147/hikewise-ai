from datetime import date, timedelta

import pytest
from django.utils import timezone

from assistant.tools import (
    LIMITS,
    ToolError,
    find_trail,
    get_fire_history_of_trail,
    get_trail_facts,
    search_documents,
)
from trails.models import Trail
from trails.tests.conftest import load


def test_find_trail_matches_words_in_any_order(loaded_beeripmo):
    [source] = find_trail("walk beeripmo")
    assert source.facts == ["Beeripmo Walk (trail_id 2250)"]


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["Wilsons Promontory", "", "  "])
def test_find_trail_says_what_is_covered_when_nothing_matches(name):
    assert find_trail(name) == [LIMITS]


def test_facts_start_with_closure(loaded_beeripmo):
    [facts] = get_trail_facts("2250")

    assert "does not mean the walk is open" in facts.facts[0]
    assert "Distance: 21 km return" in facts.facts
    assert "Grade: Grade 3" in facts.facts
    assert facts.url.startswith("https://discover.data.vic.gov.au/")


def test_old_closure_notice_gives_both_facts(loaded_beeripmo):
    Trail.objects.update(
        closure_status="FULL CLOSURE",
        closure_reason="FIRE",
        closure_start=date(2024, 7, 9),
        closure_expected_end=date(2025, 9, 19),
    )

    notice = get_trail_facts("2250")[0].facts[0]

    assert notice.startswith("Official notice: FULL CLOSURE. Reason: fire.")
    assert "Started 9 July 2024. Expected to end 19 September 2025." in notice
    assert "That date has passed, but the notice was still in the copy" in notice
    assert "does not know if the walk has reopened" in notice


def test_current_closure_notice_is_not_called_out_of_date(loaded_beeripmo):
    Trail.objects.update(
        closure_status="FULL CLOSURE",
        closure_expected_end=timezone.localdate() + timedelta(days=30),
    )

    assert "has passed" not in get_trail_facts("2250")[0].facts[0]


def test_fire_history_gives_each_fire_as_its_own_fact(loaded_beeripmo):
    [source] = get_fire_history_of_trail("2250")

    assert source.facts[0].startswith("5 recorded fires cross Beeripmo Walk.")
    assert len(source.facts) == 7
    assert "Fire season 2024 (July 2023 to June 2024): bushfire" in source.facts[2]
    assert "started 22 February 2024" in source.facts[2]
    assert "18.6 km of the track (100%)" in source.facts[2]
    assert "no name recorded, start date not recorded" in source.facts[4]


@pytest.mark.django_db
def test_no_fires_is_not_presented_as_certain(make_walk):
    load([make_walk()], [])

    [source] = get_fire_history_of_trail("1")
    assert "No recorded fire" in source.facts[0]
    assert "Records can have gaps" in source.facts[0]


@pytest.mark.django_db
def test_wrong_trail_id_is_an_error_the_ai_can_fix():
    with pytest.raises(ToolError, match="Use find_trail"):
        get_trail_facts("nope")


def test_search_finds_the_closest_meaning_without_shared_words(documents):
    first = search_documents("What should I drink on a hot day?")[0]

    assert first.title == "Hiking safety: Beat the heat"
    assert first.url == "https://example.org/hiking"
    assert first.facts == ["Carry 3 to 4 litres of water a day."]

    assert search_documents("bury my flames with dirt")[0].title == "Campfire safety"


@pytest.mark.parametrize("query", ["", "  "])
def test_empty_search_is_handled(documents, query):
    assert search_documents(query) == [LIMITS]


@pytest.mark.django_db
def test_search_before_any_documents_are_loaded():
    assert search_documents("water") == [LIMITS]
