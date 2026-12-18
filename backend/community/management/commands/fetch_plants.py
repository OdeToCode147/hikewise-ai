import gzip
import json

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from community.plants import fetch_plants


class Command(BaseCommand):
    help = "Download the official plant list from VicFlora into a dated file."

    def handle(self, *args, **options):
        fetched_at = timezone.localtime()
        rows = fetch_plants()
        folder = settings.DATA_DIR / "plants"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{fetched_at.date().isoformat()}.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as file:
            json.dump({"fetched_at": fetched_at.isoformat(), "plants": rows}, file)
        self.stdout.write(self.style.SUCCESS(f"Saved {len(rows)} names to {path}"))
