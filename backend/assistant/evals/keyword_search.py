"""The first version of the search, kept only to compare the new one against."""

import re

from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

from assistant.models import Passage


def search_by_keyword(query, limit=8):
    words = re.findall(r"\w+", query)
    if not words:
        return []
    # Match any of the words and let the ranking decide. Asking for all of them
    # finds nothing when someone types a full question.
    search = SearchQuery(" or ".join(words), search_type="websearch", config="english")
    # Titles and headings (A) count for more than the text under them (B).
    vector = SearchVector(
        "document__title", "heading", weight="A", config="english"
    ) + SearchVector("text", weight="B", config="english")
    return list(
        Passage.objects.select_related("document")
        .annotate(words=vector, rank=SearchRank(vector, search))
        .filter(words=search)
        .order_by("-rank", "document", "position")[:limit]
    )
