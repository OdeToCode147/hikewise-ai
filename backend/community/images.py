"""Makes an uploaded photo safe to store."""

import io
import warnings

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600  # pixels. Pl@ntNet needs at least 800.
MIN_PIECE = 300  # pixels. Smaller pieces are too blurry to name a plant.
MAX_PIXELS = 40_000_000  # larger would use too much of the server's memory


class BadImage(Exception):
    """Not a photo we can use. The message is shown to the person."""


def clean_image(file):
    """Return a new JPEG that holds only the picture.

    Saving a fresh copy removes hidden details such as the GPS position and phone
    model, and anything that is not really an image.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(file, formats=["JPEG", "PNG", "WEBP"])
        if image.width * image.height > MAX_PIXELS:
            raise BadImage("This photo is too large. Please use a smaller one.")
        image.draft("RGB", (MAX_SIDE, MAX_SIDE))  # saves memory on big JPEGs
        image = ImageOps.exif_transpose(image).convert("RGB")
    except BadImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Warning) as error:
        raise BadImage("This file is not a photo we can read.") from error
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    clean = Image.new("RGB", image.size)
    clean.paste(image)
    output = io.BytesIO()
    clean.save(output, "JPEG", quality=85)
    return output.getvalue()


def shows_enough_plants(image):
    """Whether scenery is green enough to look closer, judging by its colours.

    These limits come from the first version of Hikewise. Without this check, pieces of
    sky, bare branches and dry ground were often given the name of a wrong plant.
    """
    small = image.resize((200, 200), Image.Resampling.NEAREST)
    # Pillow stores a hue of 0 to 360 degrees as 0 to 255.
    hue, colour, light = np.moveaxis(np.asarray(small.convert("HSV")), -1, 0)
    blue = (hue >= 128) & (hue <= 184)
    green = (hue >= 50) & (hue <= 120) & (colour >= 40) & (light >= 40)
    water = blue & (colour >= 50) & (light >= 50) & (light <= 200)
    cloud = (colour <= 30) & (light >= 180)
    sky = (blue & (colour >= 30) & (light >= 100)) | cloud
    top_half = sky[:100]
    return green.mean() >= 0.15 and water.mean() <= 0.30 and top_half.mean() <= 0.40


def cut_into_pieces(jpeg):
    """Six equal pieces of a photo, or none if looking closer would not help."""
    image = Image.open(io.BytesIO(jpeg))
    if not shows_enough_plants(image):
        return []
    columns, rows = (2, 3) if image.height >= image.width else (3, 2)
    width, height = image.width // columns, image.height // rows
    if min(width, height) < MIN_PIECE:
        return []
    pieces = []
    for row in range(rows):
        for column in range(columns):
            left, top = column * width, row * height
            output = io.BytesIO()
            piece = image.crop((left, top, left + width, top + height))
            piece.save(output, "JPEG", quality=90)
            pieces.append(output.getvalue())
    return pieces
