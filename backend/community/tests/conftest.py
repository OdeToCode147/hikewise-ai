import io

import pytest
from django.core.cache import cache
from django.core.files.storage import storages
from PIL import Image

from community.models import Photo
from community.plants import load_plants
from trails.tests.conftest import beeripmo, loaded_beeripmo, make_walk  # noqa: F401


def row(number, name, **changes):
    """One name as VicFlora sends it."""
    return {
        "id": f"00000000-0000-0000-0000-{number:012}",
        "scientificName": name,
        "taxonRank": "species",
        "taxonomicStatus": "accepted",
        "acceptedId": None,
        "parentId": None,
        "establishmentMeans": "native",
        "degreeOfEstablishment": "native",
        "ffg": None,
        "epbc": None,
        "preferredVernacularName": None,
        "family": "Fabaceae",
        **changes,
    }


ROWS = [
    row(1, "Acacia dealbata", preferredVernacularName="Silver Wattle"),
    row(2, "Ulex europaeus", establishmentMeans="introduced"),
    row(3, "Caladenia rosella", ffg="Critically Endangered"),
    row(4, "Grevillea rosmarinifolia"),
    row(
        5,
        "Grevillea rosmarinifolia subsp. glabella",
        taxonRank="subspecies",
        ffg="Endangered",
        parentId="00000000-0000-0000-0000-000000000004",
    ),
    row(6, "Racosperma dealbatum", taxonomicStatus="synonym",
        acceptedId="00000000-0000-0000-0000-000000000001"),
    row(7, "Acacia decurrens", taxonomicStatus="misapplication",
        acceptedId="00000000-0000-0000-0000-000000000001"),
    row(8, "Old name", taxonomicStatus="synonym",
        acceptedId="00000000-0000-0000-0000-000000000001"),
    row(9, "Old name", taxonomicStatus="synonym",
        acceptedId="00000000-0000-0000-0000-000000000002"),
]  # fmt: skip


@pytest.fixture
def plants(db):
    load_plants(ROWS)


@pytest.fixture(autouse=True)
def photo_folders(settings, tmp_path, monkeypatch):
    """Every test gets its own empty photo storage, and fresh visitor limits."""
    cache.clear()
    settings.STORAGES = {
        **settings.STORAGES,
        **{
            f"{name}_photos": {
                "BACKEND": "django.core.files.storage.FileSystemStorage",
                "OPTIONS": {"location": tmp_path / name, "allow_overwrite": True},
            }
            for name in ("private", "public")
        },
    }
    # Django picks this storage once, when the app starts, so swap it here as well.
    image = Photo._meta.get_field("image")
    monkeypatch.setattr(image, "storage", storages["private_photos"])
    settings.PLANTNET_API_KEY = ""
    return tmp_path


def make_jpeg(width=1200, height=900, gps=False, kind="JPEG"):
    image = Image.new("RGB", (width, height), "green")
    exif = Image.Exif()
    if gps:
        exif[0x010F] = "SecretPhone"
        exif.get_ifd(0x8825)[1] = "S"
    file = io.BytesIO()
    image.save(file, kind, exif=exif)
    file.seek(0)
    file.name = "photo.jpg"
    return file
