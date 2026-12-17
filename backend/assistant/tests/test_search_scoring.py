from types import SimpleNamespace

from assistant.evals.questions import score_search


def test_records_the_place_of_the_right_passage_or_none():
    texts = ["Nothing useful.", "Always put the campfire out with water, not soil."]
    places = score_search(lambda question, limit: [SimpleNamespace(text=t) for t in texts])

    assert len(places) == 34
    assert places["Can I bury my fire with dirt when I leave?"] == 2
    assert places["Do I need sunblock?"] is None
