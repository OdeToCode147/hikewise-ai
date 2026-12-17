from assistant.agent import MAX_ROUNDS, ask
from trails.models import Trail

from .conftest import FakeClaude, tool_call, written


def test_runs_the_tools_then_answers_with_sources(loaded_beeripmo, documents):
    claude = FakeClaude(
        [
            "tool_use",
            tool_call("get_trail_facts", trail_id="2250"),
            tool_call("search_documents", query="heat"),
        ],
        ["end_turn", written(("The walk is 21 km return.", ["F5"]))],
    )

    result = ask("How long is it?", Trail.objects.get(), client=claude)

    assert result.answer.outcome == "answered"
    assert result.answer.sources[0]["quotes"] == ["Distance: 21 km return"]
    assert result.tools_used == ["get_trail_facts", "search_documents"]
    assert (result.input_tokens, result.output_tokens) == (200, 20)

    question, own_turn, tool_results = claude.requests[1]["messages"]
    assert "Beeripmo Walk (trail_id 2250)" in question["content"]
    assert question["content"].endswith("Question: How long is it?")
    assert own_turn["role"] == "assistant"
    facts, advice = tool_results["content"]
    assert facts["tool_use_id"] == "call_get_trail_facts"
    assert "[F5] Distance: 21 km return" in facts["content"]
    assert "Source: Hiking safety: Beat the heat" in advice["content"]


def test_tool_errors_go_back_to_the_ai(loaded_beeripmo):
    claude = FakeClaude(
        ["tool_use", tool_call("get_trail_facts", trail_id="999")],
        ["end_turn", written(("I could not find that walk.", []))],
    )

    ask("What about walk 999?", Trail.objects.get(), client=claude)

    [reply] = claude.requests[1]["messages"][-1]["content"]
    assert reply["is_error"] is True
    assert "Use find_trail" in reply["content"]


def test_stops_after_a_fixed_number_of_rounds(loaded_beeripmo):
    again = ["tool_use", tool_call("find_trail", name="Beeripmo")]
    claude = FakeClaude(*[again] * (MAX_ROUNDS + 3))

    result = ask("Loop forever", Trail.objects.get(), client=claude)

    assert len(claude.requests) == MAX_ROUNDS
    assert result.answer.outcome == "not_found"


def test_cut_off_or_declined_answers_are_never_shown(loaded_beeripmo):
    for stop_reason in ("max_tokens", "refusal"):
        claude = FakeClaude([stop_reason, written(("The walk is 21", []))])

        result = ask("How long is it?", Trail.objects.get(), client=claude)

        assert result.answer.outcome == "not_found"


def test_can_say_what_it_does_not_know_without_using_a_tool(loaded_beeripmo):
    claude = FakeClaude(["end_turn", written(("I have no weather forecast.", ["F1"]))])

    result = ask("Will it rain?", Trail.objects.get(), client=claude)

    assert "[F1] Hikewise has no weather forecast" in (
        claude.requests[0]["messages"][0]["content"]
    )
    assert result.answer.outcome == "answered"
    assert result.answer.sources[0]["title"] == "What Hikewise does not know"
