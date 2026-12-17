import pytest

from assistant.answer import build_answer, claims_safety

from .conftest import text

RECORD = ("Beeripmo Walk, official walk record", "https://example.org/walks")
FIRES = ("Beeripmo Walk, fire history", "https://example.org/fires")


def test_each_sentence_gets_its_sources_and_the_rest_are_marked():
    answer = build_answer(
        [
            text("The walk is 21 km return.", RECORD),
            text(" It is a long way. "),
            text("A bushfire crossed it in 2024.", FIRES, RECORD),
        ]
    )

    assert answer.outcome == "answered"
    assert answer.paragraphs == [
        [
            {"text": "The walk is 21 km return.", "sources": [1]},
            {"text": "It is a long way.", "sources": []},
            {"text": "A bushfire crossed it in 2024.", "sources": [1, 2]},
        ]
    ]
    assert [source["title"] for source in answer.sources] == [RECORD[0], FIRES[0]]


def test_a_sentence_split_across_blocks_keeps_its_source():
    answer = build_answer(
        [text("The record says "), text("it is 21 km", RECORD), text(".\n\nTake water.")]
    )

    assert answer.paragraphs == [
        [{"text": "The record says it is 21 km.", "sources": [1]}],
        [{"text": "Take water.", "sources": []}],
    ]


def test_numbers_with_decimal_points_do_not_split_a_sentence():
    answer = build_answer([text("It covers 18.6 km of track.", FIRES)])

    assert len(answer.paragraphs[0]) == 1


def test_answer_with_no_sources_is_replaced():
    answer = build_answer([text("Saturday will be sunny.")])

    assert answer.outcome == "not_found"
    assert "could not find" in answer.paragraphs[0][0]["text"]
    assert answer.sources == []


def test_answer_that_calls_a_walk_safe_is_replaced():
    answer = build_answer([text("It is 21 km.", RECORD), text(" The walk is safe.")])

    assert answer.outcome == "blocked"
    assert "21 km" not in str(answer.paragraphs)


@pytest.mark.parametrize(
    "sentence",
    [
        "The walk is safe.",
        "It’s perfectly safe on Saturday.",
        "The track looks safe for beginners.",
        "It is safe if you carry water.",
        "You should be safe to walk it.",
        "You're good to go!",
    ],
)
def test_safety_claims_are_caught(sentence):
    assert claims_safety(sentence)


@pytest.mark.parametrize(
    "sentence",
    [
        "I cannot judge whether the walk is safe.",
        "I can’t say if it is safe.",
        "Hikewise does not know if it is safe.",
        "This does not mean it is safe.",
        "Parks Victoria has a page on hiking safety.",
        "Follow these tips to stay safe.",
    ],
)
def test_honest_sentences_are_allowed(sentence):
    assert not claims_safety(sentence)
