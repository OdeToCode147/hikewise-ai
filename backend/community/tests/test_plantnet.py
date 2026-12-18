import pytest
import requests

from community.plantnet import PlantNetError, ask_plantnet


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
