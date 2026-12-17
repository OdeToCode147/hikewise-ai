"""Turns text into numbers that stand for its meaning.

Texts with a similar meaning get similar numbers, so "bury my fire with dirt" lands
close to "use water, not soil". The model is small and runs inside our own server,
so it costs nothing per search and sends nothing to anyone else.
"""

from functools import lru_cache

from fastembed import TextEmbedding

MODEL = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384  # how many numbers this model gives for each text


@lru_cache
def get_model():
    """Loaded on first use and then kept, because loading takes about a second."""
    return TextEmbedding(MODEL, threads=1)


def embed_passages(texts):
    # Small batches use less memory.
    return list(get_model().passage_embed(texts, batch_size=4))


def embed_question(text):
    return next(iter(get_model().query_embed(text)))
