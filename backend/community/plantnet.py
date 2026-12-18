"""Asks Pl@ntNet which plant a photo shows. Free for 500 photos a day."""

import logging

import requests
from django.conf import settings

from .models import Sighting
from .plants import find_plant

logger = logging.getLogger(__name__)

# Only compares with plants found in Australia, which avoids overseas lookalikes.
URL = "https://my-api.plantnet.org/v2/identify/k-australia"
MAX_GUESSES = 3
# Below 10% a guess is close to random, so it is not worth showing.
MINIMUM_SCORE = 0.1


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


def identify(photo, image):
    """Save what Pl@ntNet thinks, matched to the official plant list."""
    if not settings.PLANTNET_API_KEY:
        return
    try:
        guesses = ask_plantnet(image)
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
