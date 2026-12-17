"""Loads the test questions and checks them against the official data."""

import json
import re
from pathlib import Path

from assistant.models import Passage
from assistant.tools import LIMITS, get_fire_history_of_trail, get_trail_facts
from trails.models import Trail

FILE = Path(__file__).parent / "questions.json"
SEARCH_FILE = Path(__file__).parent / "search_questions.json"


def load_questions():
    return json.loads(FILE.read_text(encoding="utf-8"))


def find_bad_quotes(questions):
    """Quotes that are not in the official data, so a typo cannot skew the scores."""
    advice = plain(" ".join(Passage.objects.values_list("text", flat=True)))
    bad = []
    for question in questions:
        for quote in question["quotes"]:
            # "Grevillea Walk || Distance: ..." means: look in another walk's record.
            name, _, words = quote.rpartition(" || ")
            walk = Trail.objects.get(name=name).source_id if name else question["walk"]
            sources = [
                *get_trail_facts(walk),
                *get_fire_history_of_trail(walk),
                LIMITS,
            ]
            facts = plain(" ".join(fact for source in sources for fact in source.facts))
            if plain(words) not in facts and plain(words) not in advice:
                bad.append((question["id"], quote))
    return bad


def score_search(search, limit=8):
    """Where the right passage came in the results of each search question, or None.

    Free, because no AI is used. These questions use everyday words on purpose, so
    they differ from the words on the official pages.
    """
    questions = [
        *json.loads(SEARCH_FILE.read_text(encoding="utf-8")),
        *(
            {"question": question["question"], "any_of": question["quotes"]}
            for question in load_questions()
            if question["kind"] == "advice"
        ),
    ]
    return {
        question["question"]: next(
            (
                place
                for place, passage in enumerate(
                    search(question["question"], limit=limit), start=1
                )
                if any(plain(quote) in plain(passage.text) for quote in question["any_of"])
            ),
            None,
        )
        for question in questions
    }


def plain(text):
    return re.sub(r"\s+", " ", text.replace("’", "'")).lower()
