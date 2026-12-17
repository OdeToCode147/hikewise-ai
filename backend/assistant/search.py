"""Finds the advice passages closest in meaning to a question."""

from pgvector.django import CosineDistance

from .embeddings import embed_question
from .models import Passage


def search_passages(query, limit=8):
    """Nearest first. PostgreSQL compares every passage, which is instant for our
    46. With many thousands, the embedding column would need an index."""
    if not query.strip():
        return []
    return list(
        Passage.objects.select_related("document")
        .exclude(embedding=None)
        .order_by(CosineDistance("embedding", embed_question(query)))[:limit]
    )
