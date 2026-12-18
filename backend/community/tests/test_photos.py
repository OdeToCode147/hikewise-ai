import json

import pytest
from django.contrib.auth.models import User

from community import plantnet
from community.models import Photo
from community.plantnet import PlantNetError

from .conftest import make_jpeg

URL = "/api/trails/2250/photos/"
ON_THE_WALK = {"latitude": "-37.311475", "longitude": "143.256700"}


def send(client, **fields):
    return client.post(URL, {"image": make_jpeg(), "agreed": "true", **fields})


@pytest.fixture
def guesses(settings, monkeypatch):
    """Stands in for Pl@ntNet. Tests put the answer they need in this list."""
    settings.PLANTNET_API_KEY = "test-key"
    answer = [("Acacia dealbata", "Mimosa", 0.82)]
    monkeypatch.setattr(plantnet, "ask_plantnet", lambda image: answer)
    return answer


@pytest.fixture
def review(client, loaded_beeripmo):
    """Approve or reject every photo on the private review page."""
    User.objects.create_superuser("satya", password="test-only-password")

    def run(action):
        client.login(username="satya", password="test-only-password")
        ids = [str(photo.id) for photo in Photo.objects.all()]
        response = client.post(
            "/admin/community/photo/", {"action": action, "_selected_action": ids}
        )
        assert response.status_code == 302
        client.logout()

    return run


def gallery(photo_folders):
    path = photo_folders / "public" / "gallery.json"
    return json.loads(path.read_text())["photos"] if path.exists() else []


def test_photo_is_named_and_kept_private(
    client, loaded_beeripmo, plants, guesses, photo_folders
):
    response = send(client, caption="Regrowth", contributor="Sam", **ON_THE_WALK)

    body = response.json()
    assert response.status_code == 201
    assert body["status"] == "waiting"
    assert body["section"] >= 1
    [plant] = body["plants"]
    assert (plant["name"], plant["score"]) == ("Acacia dealbata", 0.82)
    # The local name wins. "Mimosa" is what Silver Wattle is called overseas.
    assert plant["common_name"] == "Silver Wattle"
    assert plant["official"]["status"] == "native"
    assert (photo_folders / "private" / f"{body['id']}.jpg").exists()
    assert not (photo_folders / "public").exists()


def test_only_approved_photos_become_public(
    client, loaded_beeripmo, plants, guesses, photo_folders, review
):
    photo_id = send(client, **ON_THE_WALK).json()["id"]
    public_copy = photo_folders / "public" / f"{photo_id}.jpg"

    review("approve")
    [entry] = gallery(photo_folders)
    assert entry["trail_id"] == "2250"
    assert entry["location"] == [143.2567, -37.31148]
    assert public_copy.exists()

    review("reject")
    assert gallery(photo_folders) == []
    assert not public_copy.exists()


@pytest.mark.parametrize("name", ["Caladenia rosella", "Grevillea rosmarinifolia"])
def test_possibly_rare_plants_never_show_where_they_are(
    client, loaded_beeripmo, plants, guesses, photo_folders, review, name
):
    # Even when the rare plant is only the second guess.
    guesses.append((name, "", 0.12))
    assert send(client, **ON_THE_WALK).json()["location_hidden"] is True

    review("approve")

    [entry] = gallery(photo_folders)
    assert entry["location"] is None
    assert entry["section"] is None
    assert "143.25" not in json.dumps(entry)


def test_photo_far_from_the_walk_is_refused(client, loaded_beeripmo):
    response = send(client, latitude="-37.8", longitude="144.9")

    assert response.status_code == 400
    assert "km from Beeripmo Walk" in response.json()["message"]
    assert Photo.objects.count() == 0


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"agreed": "false"}, "agree to share"),
        ({"taken_on": "2999-01-01"}, "in the future"),
        ({"latitude": "-37.3"}, "both latitude and longitude"),
        ({"caption": "x" * 301}, "300"),
    ],
)
def test_problems_are_explained(client, loaded_beeripmo, fields, message):
    response = send(client, **fields)

    assert response.status_code == 400
    assert message in response.json()["message"]


def test_photo_is_kept_when_plantnet_is_down(
    client, loaded_beeripmo, settings, monkeypatch
):
    settings.PLANTNET_API_KEY = "test-key"

    def down(image):
        raise PlantNetError("Timeout")

    monkeypatch.setattr(plantnet, "ask_plantnet", down)

    body = send(client).json()

    assert (body["identified"], body["plants"]) == (False, [])
    assert Photo.objects.count() == 1


def test_only_the_sender_can_check_or_delete_their_photo(
    client, loaded_beeripmo, photo_folders, review
):
    sent = send(client).json()
    review("approve")
    url = f"/api/photos/{sent['id']}/"

    assert client.get(url).status_code == 404
    assert client.delete(url, headers={"X-Delete-Key": "wrong"}).status_code == 404

    # One private and one public copy exist, so the check at the end means something.
    assert len(list(photo_folders.rglob("*.jpg"))) == 2
    key = {"X-Delete-Key": sent["delete_key"]}
    assert client.get(url, headers=key).json()["status"] == "approved"
    assert client.delete(url, headers=key).status_code == 204
    assert Photo.objects.count() == 0
    assert gallery(photo_folders) == []
    assert list(photo_folders.rglob("*.jpg")) == []


def test_limits_per_visitor_and_per_day(client, loaded_beeripmo, settings):
    settings.PHOTOS_PER_VISITOR = "1/day"
    assert [send(client).status_code for _ in range(2)] == [201, 429]

    settings.PHOTOS_PER_DAY = 1
    other = client.post(
        URL, {"image": make_jpeg(), "agreed": "true"}, REMOTE_ADDR="10.0.0.9"
    )
    assert other.status_code == 429


def vote(client, sighting_id, agrees, visitor):
    return client.post(
        f"/api/sightings/{sighting_id}/votes/",
        {"agrees": agrees},
        content_type="application/json",
        REMOTE_ADDR=visitor,
    )


def test_votes_decide_and_nobody_votes_twice(
    client, loaded_beeripmo, plants, guesses, photo_folders, review
):
    sighting_id = send(client).json()["plants"][0]["id"]
    assert vote(client, sighting_id, True, "1.1.1.1").status_code == 404  # not public
    review("approve")

    for _ in range(3):
        result = vote(client, sighting_id, True, "1.1.1.1").json()
    assert result == {"verdict": "unconfirmed", "votes": 1}

    vote(client, sighting_id, True, "2.2.2.2")
    assert vote(client, sighting_id, True, "3.3.3.3").json()["verdict"] == "confirmed"
    assert gallery(photo_folders)[0]["plants"][0]["verdict"] == "confirmed"

    for visitor in ("1.1.1.1", "2.2.2.2"):
        result = vote(client, sighting_id, False, visitor).json()
    assert result == {"verdict": "disputed", "votes": 3}


def test_review_page_and_waiting_photos_need_a_login(client, loaded_beeripmo):
    photo_id = send(client).json()["id"]

    for page in ("", f"{photo_id}/image/", f"{photo_id}/change/"):
        response = client.get(f"/admin/community/photo/{page}")
        assert response.status_code == 302
        assert "/login/" in response.url
