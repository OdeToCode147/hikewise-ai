import logging

import anthropic
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from trails.models import Trail

from .agent import ask
from .models import Question

logger = logging.getLogger(__name__)


class QuestionInput(serializers.Serializer):
    question = serializers.CharField(max_length=300)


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
