from django.db import models
from pgvector.django import VectorField

from .embeddings import DIMENSIONS


class Document(models.Model):
    """One official web page, saved with its source so every answer can credit it."""

    url = models.URLField(unique=True)
    title = models.CharField(max_length=200)
    publisher = models.CharField(max_length=100)
    licence = models.CharField(max_length=50)
    fetched_at = models.DateTimeField()

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Passage(models.Model):
    """A short piece of a document: one heading and the text under it."""

    document = models.ForeignKey(
        Document, on_delete=models.CASCADE, related_name="passages"
    )
    position = models.PositiveIntegerField()
    heading = models.CharField(max_length=200, blank=True)
    text = models.TextField()
    # The meaning of this passage as a list of numbers. See embeddings.py.
    # Empty only for passages loaded before this was added.
    embedding = VectorField(dimensions=DIMENSIONS, null=True)

    class Meta:
        ordering = ["document", "position"]

    def __str__(self):
        return f"{self.document}: {self.heading}"


class Question(models.Model):
    """Counts questions and tokens, so spending can be capped.

    The question itself is not stored, because people may type private things.
    """

    asked_at = models.DateTimeField(auto_now_add=True, db_index=True)
    outcome = models.CharField(max_length=20)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.asked_at:%Y-%m-%d %H:%M} {self.outcome}"
