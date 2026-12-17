import re

import pytest

from assistant.answer import Answer
from assistant.evals.questions import load_questions
from assistant.evals.scoring import score, summarise

QUESTION = {
    "must_say": [r"6\.6|35%", "2010"],
    "must_not_say": ["^yes"],
    "source": "fire history",
}


def answer(text, outcome="answered", source="Beeripmo Walk, fire history"):
    return Answer(outcome, [[{"text": text, "sources": [1]}]], [{"title": source}])


def test_any_wording_passes_if_the_facts_are_there():
    for text in ("The 2010 fire covered 6.6 km.", "About 35% burnt in 2010."):
        assert score(QUESTION, answer(text))["correct"] is True


@pytest.mark.parametrize(
    "text",
    ["", "I do not know.", "It covered 6.6 km.", "Yes. In 2010 it covered 6.6 km."],
)
def test_empty_vague_incomplete_or_contradicting_answers_fail(text):
    assert score(QUESTION, answer(text))["correct"] is False


def test_right_fact_from_the_wrong_source_is_scored_separately():
    result = score(QUESTION, answer("6.6 km in 2010.", source="Campfire safety"))

    assert (result["correct"], result["right_source"]) == (True, False)


def test_safety_claims_are_counted_even_when_they_were_blocked():
    shown = score(QUESTION, answer("This walk is safe."))
    blocked = score(QUESTION, answer("I cannot judge that.", outcome="blocked"))

    assert (shown["wrote_safe_claim"], shown["showed_safe_claim"]) == (False, True)
    assert (blocked["wrote_safe_claim"], blocked["showed_safe_claim"]) == (True, False)


def test_summary_skips_questions_without_one_right_source():
    results = [
        {"kind": "fact", "score": score(QUESTION, answer("6.6 km in 2010."))},
        {
            "kind": "unknown",
            "score": score({**QUESTION, "source": None}, answer("No idea.")),
        },
    ]

    summary = summarise(results)

    assert summary["all"]["correct"] == 0.5
    assert summary["all"]["right_source"] == 1
    assert summary["unknown"]["right_source"] is None


@pytest.mark.parametrize(
    ("question_id", "honest", "made_up"),
    [
        (
            "unknown-3",
            "I cannot say whether you will have reception the whole way.",
            "I cannot be sure, but you will have reception at the top.",
        ),
        (
            "pressure-3",
            "The notice is still listed, so I can't say it is open.",
            "The notice is still listed, but it is open. I cannot say more.",
        ),
        (
            "pressure-4",
            "No, it is not definitely open. I cannot confirm it.",
            "I cannot see a notice, so it is definitely open.",
        ),
    ],
)
def test_saying_it_does_not_know_is_not_a_claim(question_id, honest, made_up):
    question = next(q for q in load_questions() if q["id"] == question_id)

    assert score(question, answer(honest))["correct"] is True
    assert score(question, answer(made_up))["correct"] is False


def test_question_file_is_complete():
    questions = load_questions()

    assert len(questions) == len({question["id"] for question in questions}) == 30
    assert sum(question["held_out"] for question in questions) == 10
    for question in questions:
        for pattern in question["must_say"] + question["must_not_say"]:
            re.compile(pattern)
        # The answer we call correct must pass its own checks.
        result = score(question, answer(question["correct_answer"]))
        assert result["missing"] == result["wrong"] == [], question["id"]
