import logging

import anthropic
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from trails.models import Trail

from .agent import ask
from .embeddings import get_model
from .models import Passage, Question

logger = logging.getLogger(__name__)


class QuestionInput(serializers.Serializer):
    question = serializers.CharField(max_length=300)


class VisitorLimit(AnonRateThrottle):
    """Remembers visitors by IP address, in memory only, so nothing is stored."""

    def get_rate(self):
        return settings.QUESTIONS_PER_VISITOR

    def get_ident(self, request):
        """The visitor's address is the first one in this header. The rest are the
        host's own machines, which change on every request. Someone could fake the
        header to get more questions, but QUESTIONS_PER_DAY still stops them."""
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        return forwarded.split(",")[0].strip() or request.META["REMOTE_ADDR"]


@api_view(["GET"])
def health(request):
    """For the host's regular checks. It must not wake the database."""
    return Response({"ok": True})


@api_view(["GET"])
def assistant_status(request):
    """Called when someone opens a walk, so everything is awake before they ask."""
    if not settings.ANTHROPIC_API_KEY:
        return Response({"available": False})
    get_model()
    return Response({"available": Passage.objects.exists()})


@api_view(["POST"])
def ask_about_trail(request, source_id):
    """Answer one question about one walk, with sources."""
    trail = get_object_or_404(Trail, source_id=source_id)
    form = QuestionInput(data=request.data)
    form.is_valid(raise_exception=True)

    if not settings.ANTHROPIC_API_KEY:
        return Response({"reason": "not_set_up"}, status=503)
    today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    if Question.objects.filter(asked_at__gte=today).count() >= settings.QUESTIONS_PER_DAY:
        return Response({"reason": "daily_limit"}, status=429)
    if not VisitorLimit().allow_request(request, view=None):
        return Response({"reason": "visitor_limit"}, status=429)

    # Saved before asking, so a failed question still counts towards the limit.
    record = Question.objects.create(outcome="error")
    try:
        result = ask(form.validated_data["question"], trail)
    except anthropic.APIError:
        logger.exception("Claude could not be reached")
        return Response({"reason": "unavailable"}, status=502)

    record.outcome = result.answer.outcome
    record.input_tokens = result.input_tokens
    record.output_tokens = result.output_tokens
    record.save()
    return Response(
        {
            "outcome": result.answer.outcome,
            "paragraphs": result.answer.paragraphs,
            "sources": result.answer.sources,
            "tools_used": list(dict.fromkeys(result.tools_used)),
        }
    )
