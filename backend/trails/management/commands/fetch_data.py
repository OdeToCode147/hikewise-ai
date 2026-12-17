import gzip
import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from trails import sources

# Roughly half of what we saw on 17 December 2026. Fewer means something broke.
MINIMUM_WALKS = 100
MINIMUM_FIRES = 1200


class Command(BaseCommand):
    help = "Download walks and nearby fires into a dated folder."

    def handle(self, *args, **options):
        fetched_at = timezone.localtime()

        self.stdout.write("Downloading walks...")
        walks = sources.fetch_walks()
        self.stdout.write(f"{len(walks)} walks. Downloading nearby fires...")
        fires = sources.fetch_fires_near(walks)
        self.stdout.write(f"{len(fires)} fire shapes.")

        if len(walks) < MINIMUM_WALKS or len(fires) < MINIMUM_FIRES:
            raise CommandError("Far fewer rows than expected. Nothing was saved.")

        folder = settings.DATA_DIR / "raw" / fetched_at.date().isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        for name, features in (("walks", walks), ("fires", fires)):
            with gzip.open(folder / f"{name}.geojson.gz", "wt", encoding="utf-8") as file:
                json.dump({"type": "FeatureCollection", "features": features}, file)
        (folder / "manifest.json").write_text(
            json.dumps(
                {
                    "fetched_at": fetched_at.isoformat(),
                    "walks": {**sources.WALKS, "rows": len(walks)},
                    "fires": {**sources.FIRES, "rows": len(fires)},
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        self.stdout.write(self.style.SUCCESS(f"Saved to {folder}"))
