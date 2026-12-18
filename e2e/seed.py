"""Fills the empty test database: the real walks, and one made-up reviewer."""

import gzip
import json

from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone

from trails import sources
from trails.loading import load_all

path = sorted((settings.DATA_DIR / "raw").glob("*/walks.geojson.gz"))[-1]
with gzip.open(path, "rt", encoding="utf-8") as file:
    walks = json.load(file)["features"]
# No fires, because the map reads those from files.
load_all(walks, [], sources.WALKS, sources.FIRES, timezone.now())

# This login exists only inside the test copy of the app.
User.objects.create_superuser("reviewer", password="only-for-browser-tests")
