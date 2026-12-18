import anthropic
import httpx2
import pytest
from django.core.cache import cache

from assistant import views
from assistant.agent import Result
from assistant.answer import Answer
from assistant.models import Question

URL = "/api/trails/2250/questions/"


@pytest.fixture
def with_key(settings):
    settings.ANTHROPIC_API_KEY = "test-key"


@pytest.fixture(autouse=True)
def no_real_calls(monkeypatch):
    cache.clear()  # forget earlier visitors

    def fail(*args):
        raise AssertionError("This test should not ask Claude")

    monkeypatch.setattr(views, "ask", fail)


def post(client, question="How long is it?"):
    return client.post(URL, {"question": question}, content_type="application/json")


def test_returns_the_answer_and_records_only_the_usage(
    client, loaded_beeripmo, with_key, monkeypatch
):
    answer = Answer("answered", [[{"text": "It is 21 km.", "sources": [1]}]], [{}])
    result = Result(answer, ["find_trail", "find_trail"], 500, 50)
    monkeypatch.setattr(views, "ask", lambda question, trail: result)

    body = post(client).json()

    assert body["paragraphs"][0][0]["text"] == "It is 21 km."
    assert body["tools_used"] == ["find_trail"]
    record = Question.objects.get()
    assert (record.outcome, record.input_tokens, record.output_tokens) == (
        "answered",
        500,
        50,
    )


def test_daily_limit_stops_spending(client, loaded_beeripmo, with_key, settings):
    settings.QUESTIONS_PER_DAY = 2
    for _ in range(2):
        Question.objects.create(outcome="answered")

    response = post(client)

    assert response.status_code == 429
    assert response.json() == {"reason": "daily_limit"}


def test_failed_calls_are_reported_and_still_counted(
    client, loaded_beeripmo, with_key, monkeypatch
):
    def unreachable(*args):
        raise anthropic.APIConnectionError(
            request=httpx2.Request("POST", "https://example.org")
        )

    monkeypatch.setattr(views, "ask", unreachable)

    assert post(client).status_code == 502
    assert Question.objects.get().outcome == "error"


def test_without_a_key_only_the_question_box_is_off(client, loaded_beeripmo, settings):
    settings.ANTHROPIC_API_KEY = ""

    assert post(client).json() == {"reason": "not_set_up"}
    assert client.get("/api/trails/2250/").status_code == 200


@pytest.mark.parametrize("question", ["", "   ", "x" * 301])
def test_empty_or_very_long_questions_are_rejected(
    client, loaded_beeripmo, with_key, question
):
    assert post(client, question).status_code == 400


@pytest.mark.django_db
def test_unknown_walk_is_not_found(client):
    assert post(client).status_code == 404


def test_one_visitor_cannot_use_up_every_question(
    client, loaded_beeripmo, with_key, monkeypatch, settings
):
    settings.QUESTIONS_PER_VISITOR = "2/day"
    monkeypatch.setattr(
        views, "ask", lambda question, trail: Result(Answer("answered", [], []))
    )

    def ask_from(visitor, proxy):
        return client.post(
            URL,
            {"question": "How long is it?"},
            content_type="application/json",
            HTTP_X_FORWARDED_FOR=f"{visitor}, {proxy}",
        )

    # The host sends each request through a different machine of its own.
    replies = [ask_from("203.0.113.5", f"10.0.0.{number}") for number in range(3)]

    assert [reply.status_code for reply in replies] == [200, 200, 429]
    assert replies[-1].json() == {"reason": "visitor_limit"}
    assert ask_from("203.0.113.6", "10.0.0.1").status_code == 200


def test_status_says_if_the_assistant_can_answer(client, documents, with_key, settings):
    assert client.get("/api/assistant/").json() == {"available": True}

    settings.ANTHROPIC_API_KEY = ""
    assert client.get("/api/assistant/").json() == {"available": False}


def test_health_check_works_without_the_database(client):
    # pytest-django fails any test that touches the database without asking.
    assert client.get("/api/health/").json() == {"ok": True}
