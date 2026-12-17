"""Checks what the AI wrote before anyone sees it.

Every fact a tool finds gets an ID. The AI must say which IDs back each sentence,
and this file turns them into sources. The rules are enforced here in code, and
not only by asking the AI nicely:
1. A source is shown only if the fact was really given to the AI.
2. A sentence without one is marked, and an answer without any is replaced.
3. An answer that calls a walk safe is replaced.
"""

import json
import re
from dataclasses import dataclass, field

NOT_FOUND = (
    "I could not find an answer to that in my sources. Try asking about this walk’s "
    "closure notice, fire history or grade, or how to prepare for a walk."
)
BLOCKED = (
    "I cannot judge whether a walk is safe, so I have not shown this answer. Please "
    "check the official pages below."
)

SAFE_CLAIM = re.compile(
    r"\b(is|are|it['’]s|looks?|seems?|appears?|be|considered|perfectly|completely)\b"
    r"[^.]{0,30}\bsafe\b|\bsafe to (walk|hike|go|visit|use)\b|\bgood to go\b",
    re.IGNORECASE,
)
# "I cannot say if it is safe" is fine, but "It is safe if you carry water" is not,
# so this only looks at the words up to "safe".
NOT_A_CLAIM = re.compile(
    r"\b(not|never|cannot|whether|unable|(say|know|tell|judge|check|ask) if)\b|n['’]t\b",
    re.IGNORECASE,
)


def strict_object(**properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


# The shape the API makes Claude's answer follow.
ANSWER_FORMAT = {
    "type": "json_schema",
    "schema": strict_object(
        paragraphs={
            "type": "array",
            "items": strict_object(
                sentences={
                    "type": "array",
                    "items": strict_object(
                        text={"type": "string"},
                        facts={"type": "array", "items": {"type": "string"}},
                    ),
                }
            ),
        }
    ),
}


class FactBook:
    """Every fact the tools have found for one question, each with its own ID."""

    def __init__(self):
        self.facts = {}  # "F1": (source, fact)

    def add(self, source):
        """Write a source out for the AI, with an ID in front of each fact."""
        lines = [f"Source: {source.title}"]
        for fact in source.facts:
            lines.append(f"[{self.id_for(source, fact)}] {fact}")
        return "\n".join(lines)

    def id_for(self, source, fact):
        for fact_id, known in self.facts.items():
            if known == (source, fact):
                return fact_id
        fact_id = f"F{len(self.facts) + 1}"
        self.facts[fact_id] = (source, fact)
        return fact_id


@dataclass
class Answer:
    outcome: str  # "answered", "not_found" or "blocked"
    # Paragraphs of sentences: [[{"text": "...", "sources": [1, 2]}]]
    paragraphs: list = field(default_factory=list)
    sources: list = field(default_factory=list)

    @classmethod
    def replacement(cls, outcome, text):
        return cls(outcome, [[{"text": text, "sources": []}]])


def claims_safety(sentence):
    claim = SAFE_CLAIM.search(sentence)
    return bool(claim) and not NOT_A_CLAIM.search(sentence[: claim.end()])


def build_answer(reply, fact_book):
    """Turn the AI's JSON reply into checked sentences with numbered sources."""
    try:
        written = json.loads(reply)["paragraphs"]
    except ValueError:
        return Answer.replacement("not_found", NOT_FOUND)

    answer = Answer("answered")
    for paragraph in written:
        sentences = [
            {
                "text": sentence["text"].strip(),
                "sources": sorted(
                    {
                        number_source(answer.sources, *fact_book.facts[fact_id])
                        # Claude sometimes writes "[F6]" instead of "F6".
                        for fact_id in re.findall(r"F\d+", " ".join(sentence["facts"]))
                        if fact_id in fact_book.facts  # ignore IDs the AI made up
                    }
                ),
            }
            for sentence in paragraph["sentences"]
            if sentence["text"].strip()
        ]
        if sentences:
            answer.paragraphs.append(sentences)

    if any(
        claims_safety(sentence["text"])
        for sentences in answer.paragraphs
        for sentence in sentences
    ):
        return Answer.replacement("blocked", BLOCKED)
    if not answer.sources:
        return Answer.replacement("not_found", NOT_FOUND)
    return answer


def number_source(sources, source, fact):
    """The source's number in the list, adding it the first time it is used."""
    for entry in sources:
        if (entry["title"], entry["url"]) == (source.title, source.url):
            break
    else:
        entry = {
            "number": len(sources) + 1,
            "title": source.title,
            "url": source.url,
            "quotes": [],
        }
        sources.append(entry)
    if fact not in entry["quotes"]:
        entry["quotes"].append(fact)
    return entry["number"]
