"""Asks Pl@ntNet which plant a photo shows. Free for 500 photos a day."""

import logging
from concurrent.futures import ThreadPoolExecutor

import requests
from django.conf import settings

from .images import cut_into_pieces
from .models import Sighting
from .plants import find_plant

logger = logging.getLogger(__name__)

# Only compares with plants found in Australia, which avoids overseas lookalikes.
URL = "https://my-api.plantnet.org/v2/identify/k-australia"
MAX_GUESSES = 3
# Below 10% a guess is close to random, so it is not worth showing.
MINIMUM_SCORE = 0.1
# Pl@ntNet expects a close-up. When the best guess for a whole photo is weaker than
# this, it is probably scenery, so we also ask about pieces of it. A piece must reach
# the same score, because one photo then gets several chances to be wrong.
CLEAR_SCORE = 0.3


class PlantNetError(Exception):
    """Pl@ntNet could not be reached or refused the request."""


def ask_plantnet(image):
    """The best guesses for a JPEG, as (name, common name, score)."""
    try:
        response = requests.post(
            URL,
            params={
                "api-key": settings.PLANTNET_API_KEY,
                "lang": "en",
                "nb-results": MAX_GUESSES,
            },
            files={"images": ("photo.jpg", image, "image/jpeg")},
            timeout=30,
        )
    except requests.RequestException as error:
        # Never log the error itself, because its address contains the API key.
        raise PlantNetError(type(error).__name__) from None
    if response.status_code == 404:
        return []  # Pl@ntNet's way of saying "no plant found"
    if response.status_code != 200:
        raise PlantNetError(f"status {response.status_code}")
    return [
        (
            result["species"]["scientificNameWithoutAuthor"],
            next(iter(result["species"].get("commonNames") or []), ""),
            result["score"],
        )
        for result in response.json()["results"][:MAX_GUESSES]
        if result["score"] >= MINIMUM_SCORE
    ]


def find_plants(image):
    """The best guesses for a photo, looking closer when the whole photo is unclear."""
    guesses = ask_plantnet(image)
    if guesses and guesses[0][2] >= CLEAR_SCORE:
        return guesses

    def best_guess(piece):
        try:
            return ask_plantnet(piece)[:1]
        except PlantNetError as error:
            logger.warning("Pl@ntNet failed on a piece: %s", error)
            return []

    with ThreadPoolExecutor(max_workers=3) as pool:
        answers = list(pool.map(best_guess, cut_into_pieces(image)))
    found = {}
    for name, common_name, score in sorted(sum(answers, []), key=lambda g: g[2]):
        if score >= CLEAR_SCORE:
            found[name] = (name, common_name, score)  # the highest score comes last
    best_first = sorted(found.values(), key=lambda guess: guess[2], reverse=True)
    return best_first[:MAX_GUESSES] or guesses


def identify(photo, image):
    """Save what Pl@ntNet thinks, matched to the official plant list."""
    if not settings.PLANTNET_API_KEY:
        return
    try:
        guesses = find_plants(image)
    except PlantNetError as error:
        logger.error("Pl@ntNet failed: %s", error)
        return  # the photo is kept, just without a plant name
    Sighting.objects.bulk_create(
        Sighting(
            photo=photo,
            rank=rank,
            name=name,
            common_name=common_name,
            score=score,
            plant=find_plant(name),
        )
        for rank, (name, common_name, score) in enumerate(guesses, start=1)
    )
    photo.identified = True
    photo.save(update_fields=["identified"])
