"""Loads the test questions and checks them against the official data."""

import json
import re
from pathlib import Path

from assistant.models import Passage
from assistant.search import search_passages
from assistant.tools import LIMITS, get_fire_history_of_trail, get_trail_facts
from trails.models import Trail

FILE = Path(__file__).parent / "questions.json"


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


def score_search(questions):
    """How often search alone finds the right passage. Free, because no AI is used."""
    results = {}
    for question in questions:
        if question["kind"] == "advice":
            passages = search_passages(question["question"])
            results[question["id"]] = any(
                plain(quote) in plain(passage.text)
                for quote in question["quotes"]
                for passage in passages
            )
    return results


def plain(text):
    return re.sub(r"\s+", " ", text.replace("’", "'")).lower()
