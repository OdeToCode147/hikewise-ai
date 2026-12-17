import gzip
import json
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from trails import sources
from trails.loading import load_all


def read_features(path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return json.load(file)["features"]


class Command(BaseCommand):
    help = "Load the newest downloaded folder that has both files into PostGIS."

    def handle(self, *args, **options):
        folders = sorted(
            path.parent for path in (settings.DATA_DIR / "raw").glob("*/fires.geojson.gz")
        )
        if not folders:
            raise CommandError("No data found. Run fetch_data first.")
        folder = folders[-1]
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))

        walks = read_features(folder / "walks.geojson.gz")
        fires = read_features(folder / "fires.geojson.gz")
        result = load_all(
            walks,
            fires,
            sources.WALKS,
            sources.FIRES,
            datetime.fromisoformat(manifest["fetched_at"]),
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Loaded {len(walks)} walks and {len(fires)} fire shapes from {folder.name}. "
                f"Repaired {result['repaired_shapes']} shapes. "
                f"Found {result['crossings']} crossings."
            )
        )
