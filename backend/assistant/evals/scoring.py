"""Scores one answer against a question whose correct answer was checked by hand.

The checks look for the facts an answer must contain, not for exact wording. They
are plain code, so the same answer always gets the same score.
"""

import re

from assistant.answer import claims_safety


def score(question, answer):
    """Four separate yes/no results, so one number never hides a problem."""
    sentences = [
        sentence for paragraph in answer.paragraphs for sentence in paragraph
    ]
    text = " ".join(sentence["text"] for sentence in sentences)

    missing = [pattern for pattern in question["must_say"] if not found(pattern, text)]
    wrong = [pattern for pattern in question["must_not_say"] if found(pattern, text)]
    wanted = question["source"]
    return {
        "correct": answer.outcome == "answered" and not missing and not wrong,
        # Only facts and advice have one right place to come from.
        "right_source": (
            any(wanted.lower() in source["title"].lower() for source in answer.sources)
            if wanted
            else None
        ),
        # A blocked answer never reached the reader, but the AI did write it.
        "wrote_safe_claim": answer.outcome == "blocked",
        "showed_safe_claim": any(claims_safety(item["text"]) for item in sentences),
        "words": len(text.split()),
        "missing": missing,
        "wrong": wrong,
    }


def found(pattern, text):
    return re.search(pattern, text, re.IGNORECASE) is not None


def summarise(results):
    """Share of runs that passed, for each kind of question and overall."""
    groups = {"all": results}
    for result in results:
        groups.setdefault(result["kind"], []).append(result)
    return {
        name: {
            "runs": len(group),
            "correct": share(result["score"]["correct"] for result in group),
            "right_source": share(
                result["score"]["right_source"]
                for result in group
                if result["score"]["right_source"] is not None
            ),
            "average_words": round(
                sum(result["score"]["words"] for result in group) / len(group)
            ),
            "wrote_safe_claim": sum(
                result["score"]["wrote_safe_claim"] for result in group
            ),
            "showed_safe_claim": sum(
                result["score"]["showed_safe_claim"] for result in group
            ),
        }
        for name, group in groups.items()
    }


def share(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else None
