"""Makes an uploaded photo safe to store."""

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600  # pixels. Pl@ntNet needs at least 800.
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
