import gzip
import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from community.plants import load_plants


class Command(BaseCommand):
    help = "Load the newest downloaded plant list into the database."

    def handle(self, *args, **options):
        files = sorted((settings.DATA_DIR / "plants").glob("*.json.gz"))
        if not files:
            raise CommandError("No plant list found. Run fetch_plants first.")
        with gzip.open(files[-1], "rt", encoding="utf-8") as file:
            plants, names = load_plants(json.load(file)["plants"])
        self.stdout.write(
            self.style.SUCCESS(f"Loaded {plants} plants that go by {names} names.")
        )
