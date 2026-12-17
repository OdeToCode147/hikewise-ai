"""Checks what the AI wrote before anyone sees it.

Three rules, enforced by code and not only by the prompt:
1. Every sentence shows its source, or is marked as having none.
2. An answer with no sources at all is replaced.
3. An answer that calls a walk safe is replaced.
"""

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
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"‘'])")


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


def build_answer(blocks):
    """Turn the AI's text blocks and their citations into checked sentences."""
    sources = []
    text = ""
    cited = []  # (start, end, source number)
    for block in blocks:
        if block.type != "text":
            continue
        start = len(text)
        text += block.text
        for citation in block.citations or []:
            number = number_source(sources, citation)
            cited.append((start, len(text), number))

    paragraphs = []
    for start, end in spans(text, re.compile(r"\n+")):
        sentences = []
        for first, last in spans(text[start:end], SENTENCE_END):
            first, last = first + start, last + start
            sentences.append(
                {
                    "text": text[first:last].strip(),
                    "sources": sorted(
                        {
                            number
                            for cite_start, cite_end, number in cited
                            if has_text(text, max(first, cite_start), min(last, cite_end))
                        }
                    ),
                }
            )
        paragraphs.append(sentences)

    every_sentence = [sentence for part in paragraphs for sentence in part]
    if any(claims_safety(sentence["text"]) for sentence in every_sentence):
        return Answer.replacement("blocked", BLOCKED)
    if not any(sentence["sources"] for sentence in every_sentence):
        return Answer.replacement("not_found", NOT_FOUND)
    return Answer("answered", paragraphs, sources)


def number_source(sources, citation):
    for source in sources:
        if (source["title"], source["url"]) == (citation.title, citation.source):
            break
    else:
        source = {
            "number": len(sources) + 1,
            "title": citation.title,
            "url": citation.source,
            "quotes": [],
        }
        sources.append(source)
    if citation.cited_text not in source["quotes"]:
        source["quotes"].append(citation.cited_text)
    return source["number"]


def spans(text, separator):
    """Start and end of each piece of text between separators, skipping blanks."""
    start = 0
    for match in [*separator.finditer(text), None]:
        end = match.start() if match else len(text)
        if text[start:end].strip():
            yield start, end
        if match:
            start = match.end()


def has_text(text, start, end):
    """True when the overlap holds a word, not just a space or a full stop."""
    return start < end and any(character.isalnum() for character in text[start:end])
