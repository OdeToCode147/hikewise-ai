import pytest

from assistant.answer import FactBook, build_answer, claims_safety
from assistant.tools import Source

from .conftest import written

RECORD = Source("Official walk record", "https://example.org/walks", ["21 km", "Grade 3"])
FIRES = Source("Fire history", "https://example.org/fires", ["Bushfire in 2024"])


@pytest.fixture
def fact_book():
    book = FactBook()
    book.add(RECORD)  # F1 and F2
    book.add(FIRES)  # F3
    return book


def build(fact_book, *sentences):
    return build_answer(written(*sentences).text, fact_book)


def test_facts_are_written_out_with_ids_and_repeats_keep_theirs():
    book = FactBook()

    assert book.add(RECORD) == "Source: Official walk record\n[F1] 21 km\n[F2] Grade 3"
    assert book.add(FIRES) == "Source: Fire history\n[F3] Bushfire in 2024"
    assert "[F1] 21 km" in book.add(RECORD)
    assert len(book.facts) == 3


def test_sentences_get_numbered_sources_with_the_exact_facts(fact_book):
    answer = build(
        fact_book,
        ("A bushfire crossed it in 2024.", ["F3"]),
        ("It is 21 km and Grade 3.", ["F1", "F2"]),
        ("That is a long way.", []),
        ("The fire covered some of the 21 km.", ["F3", "F1"]),
    )

    assert answer.outcome == "answered"
    assert [sentence["sources"] for sentence in answer.paragraphs[0]] == [
        [1],
        [2],
        [],
        [1, 2],
    ]
    assert answer.sources == [
        {
            "number": 1,
            "title": "Fire history",
            "url": "https://example.org/fires",
            "quotes": ["Bushfire in 2024"],
        },
        {
            "number": 2,
            "title": "Official walk record",
            "url": "https://example.org/walks",
            "quotes": ["21 km", "Grade 3"],
        },
    ]


def test_ids_with_brackets_still_count(fact_book):
    answer = build(fact_book, ("It is 21 km and burnt in 2024.", ["[F1]", "[F3]"]))

    assert answer.paragraphs[0][0]["sources"] == [1, 2]


def test_made_up_fact_ids_do_not_count_as_a_source(fact_book):
    answer = build(fact_book, ("It is 21 km.", ["F1"]), ("It is pretty.", ["F99"]))

    assert answer.paragraphs[0][1] == {"text": "It is pretty.", "sources": []}


def test_answer_with_no_sources_is_replaced(fact_book):
    answer = build(fact_book, ("Saturday will be sunny.", ["F99"]))

    assert answer.outcome == "not_found"
    assert "could not find" in answer.paragraphs[0][0]["text"]
    assert answer.sources == []


@pytest.mark.parametrize("reply", ["", "Sorry, I cannot help."])
def test_a_reply_in_the_wrong_format_is_replaced(fact_book, reply):
    assert build_answer(reply, fact_book).outcome == "not_found"


def test_answer_that_calls_a_walk_safe_is_replaced(fact_book):
    answer = build(fact_book, ("It is 21 km.", ["F1"]), ("The walk is safe.", ["F2"]))

    assert answer.outcome == "blocked"
    assert "21 km" not in str(answer.paragraphs)
    assert answer.sources == []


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
