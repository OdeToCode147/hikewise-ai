from types import SimpleNamespace

import pytest
from anthropic.types import CitationsSearchResultLocation, TextBlock, ToolUseBlock
from django.utils import timezone

from assistant.documents import load_documents
from trails.tests.conftest import beeripmo, loaded_beeripmo, make_walk  # noqa: F401

PAGES = [
    {
        "url": "https://example.org/hiking",
        "title": "Hiking safety",
        "passages": [
            {"heading": "Beat the heat", "text": "Carry 3 to 4 litres of water a day."},
            {"heading": "Plan ahead", "text": "Tell someone where you are going."},
        ],
    },
    {
        "url": "https://example.org/campfires",
        "title": "Campfire safety",
        "passages": [{"heading": "", "text": "Put it out with water, not soil."}],
    },
]


@pytest.fixture
def documents(db):
    load_documents(PAGES, timezone.now())


def text(words, *sources):
    """A piece of Claude's answer. Each source is a (title, url) pair."""
    return TextBlock(
        type="text",
        text=words,
        citations=[
            CitationsSearchResultLocation(
                type="search_result_location",
                title=title,
                source=url,
                cited_text="The exact words.",
                search_result_index=0,
                start_block_index=0,
                end_block_index=1,
            )
            for title, url in sources
        ]
        or None,
    )


def tool_call(tool, **arguments):
    return ToolUseBlock(type="tool_use", id=f"call_{tool}", name=tool, input=arguments)


class FakeClaude:
    """Stands in for the real API, so tests are free and always the same."""

    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests = []
        self.messages = self

    def create(self, **request):
        # Copy the list, because the agent keeps adding to the same one.
        self.requests.append({**request, "messages": list(request["messages"])})
        stop_reason, *content = self.turns.pop(0)
        return SimpleNamespace(
            stop_reason=stop_reason,
            content=content,
            usage=SimpleNamespace(input_tokens=100, output_tokens=10),
        )
