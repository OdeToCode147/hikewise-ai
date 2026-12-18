import csv

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from community.models import Plant
from community.weeds import load_weeds


class Command(BaseCommand):
    help = "Add the official weed ratings to the plant list. Run after load_plants."

    def handle(self, *args, **options):
        if not Plant.objects.exists():
            raise CommandError("No plants found. Run load_plants first.")
        path = settings.DATA_DIR / "weeds" / "2022.csv"
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        matched = load_weeds(rows)
        self.stdout.write(
            self.style.SUCCESS(f"Rated {matched} plants from {len(rows)} on the list.")
        )
