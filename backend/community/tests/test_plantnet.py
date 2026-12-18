import pytest
import requests

from community import plantnet
from community.plantnet import PlantNetError, ask_plantnet, find_plants


class Reply:
    def __init__(self, status_code, results=()):
        self.status_code = status_code
        self.results = list(results)

    def json(self):
        return {"results": self.results}


def result(name, score, common_names=()):
    return {
        "score": score,
        "species": {
            "scientificNameWithoutAuthor": name,
            "commonNames": list(common_names),
        },
    }


def test_keeps_the_best_guesses_and_drops_very_weak_ones(monkeypatch):
    reply = Reply(200, [result("A b", 0.7, ["Wattle", "Tree"]), result("C d", 0.05)])
    monkeypatch.setattr(requests, "post", lambda *args, **options: reply)

    assert ask_plantnet(b"jpeg") == [("A b", "Wattle", 0.7)]


def test_no_plant_found_is_not_an_error(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *args, **options: Reply(404))

    assert ask_plantnet(b"jpeg") == []


def test_errors_never_reveal_the_key(monkeypatch, settings):
    settings.PLANTNET_API_KEY = "very-secret"

    def fail(*args, **options):
        raise requests.ConnectionError("https://my-api.plantnet.org?api-key=very-secret")

    monkeypatch.setattr(requests, "post", fail)

    with pytest.raises(PlantNetError) as error:
        ask_plantnet(b"jpeg")
    assert "very-secret" not in str(error.value)


def answer_with(monkeypatch, answers, pieces=(b"1", b"2", b"3")):
    """Pretend Pl@ntNet, with one answer for the whole photo and one for each piece."""
    asked = []

    def ask(image):
        asked.append(image)
        answer = answers.get(image, [])
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(plantnet, "ask_plantnet", ask)
    monkeypatch.setattr(plantnet, "cut_into_pieces", lambda image: list(pieces))
    return asked


def test_a_clear_photo_is_asked_about_once(monkeypatch):
    asked = answer_with(monkeypatch, {b"whole": [("A b", "", 0.8), ("C d", "", 0.1)]})

    assert find_plants(b"whole") == [("A b", "", 0.8), ("C d", "", 0.1)]
    assert asked == [b"whole"]


def test_scenery_is_searched_piece_by_piece(monkeypatch):
    answers = {
        b"1": [("A b", "", 0.4), ("Second guess", "", 0.35)],
        b"2": [("C d", "", 0.5)],
        b"3": [("A b", "", 0.6)],
    }
    answer_with(monkeypatch, answers)

    # Each plant once, with its best score, and only the first guess for each piece.
    assert find_plants(b"whole") == [("A b", "", 0.6), ("C d", "", 0.5)]


def test_weak_names_from_pieces_are_not_used(monkeypatch):
    whole = [("A b", "", 0.15)]
    answer_with(monkeypatch, {b"whole": whole, b"1": [("C d", "", 0.29)]})

    assert find_plants(b"whole") == whole


def test_one_failed_piece_does_not_lose_the_others(monkeypatch):
    answers = {b"1": PlantNetError("status 500"), b"2": [("C d", "", 0.5)]}
    answer_with(monkeypatch, answers)

    assert find_plants(b"whole") == [("C d", "", 0.5)]
