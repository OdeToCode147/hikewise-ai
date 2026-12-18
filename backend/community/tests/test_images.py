import io

import pytest
from PIL import Image

from community.images import BadImage, MAX_SIDE, clean_image, cut_into_pieces

from .conftest import make_jpeg


def test_hidden_details_are_removed():
    original = make_jpeg(gps=True)
    assert b"SecretPhone" in original.getvalue()

    cleaned = clean_image(original)

    assert b"SecretPhone" not in cleaned
    assert not Image.open(io.BytesIO(cleaned)).getexif()


def test_large_photos_are_made_smaller_and_become_jpeg():
    image = Image.open(io.BytesIO(clean_image(make_jpeg(4000, 3000, kind="PNG"))))

    assert image.size == (MAX_SIDE, MAX_SIDE * 3 // 4)
    assert image.format == "JPEG"


@pytest.mark.parametrize("content", [b"", b"<script>", b"\xff\xd8\xff broken"])
def test_files_that_are_not_photos_are_refused(content):
    with pytest.raises(BadImage, match="not a photo"):
        clean_image(io.BytesIO(content))


def test_huge_photos_are_refused_before_they_fill_the_memory(monkeypatch):
    monkeypatch.setattr("community.images.MAX_PIXELS", 1000)

    with pytest.raises(BadImage, match="too large"):
        clean_image(make_jpeg())


def solid(colour, size=(1200, 1500)):
    output = io.BytesIO()
    Image.new("RGB", size, colour).save(output, "JPEG")
    return output.getvalue()


def test_green_scenery_is_cut_into_six_pieces():
    upright, wide = solid("green"), solid("green", size=(1500, 1200))

    for photo, size in [(upright, (600, 500)), (wide, (500, 600))]:
        pieces = [Image.open(io.BytesIO(piece)) for piece in cut_into_pieces(photo)]
        assert [piece.size for piece in pieces] == [size] * 6


@pytest.mark.parametrize("colour", ["skyblue", "white", "saddlebrown", "navy"])
def test_photos_without_much_green_are_not_cut(colour):
    assert cut_into_pieces(solid(colour)) == []


def test_small_photos_are_not_cut():
    assert cut_into_pieces(solid("green", size=(500, 751))) == []
