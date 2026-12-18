import csv

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from openpyxl import load_workbook

from community.weeds import RATINGS

PAGE = "https://www.environment.vic.gov.au/invasive-plants-and-animals/weed-risk-ratings"


class Command(BaseCommand):
    help = (
        "Copy the names and ratings out of the official weed spreadsheet. "
        f"Download it by hand from {PAGE} into the data folder first."
    )

    def handle(self, *args, **options):
        files = sorted(settings.DATA_DIR.glob("*weeds*.xlsx"))
        if not files:
            raise CommandError(f"No weed spreadsheet found. Download it from {PAGE}")
        sheets = load_workbook(files[-1], read_only=True, data_only=True)
        sheet = next(sheet for sheet in sheets if sheet.title.startswith("Advisory list"))
        lines = sheet.iter_rows(values_only=True)
        headings = next(lines)
        rows = []
        for line in lines:
            row = dict(zip(headings, line, strict=False))
            if not row["Scientific name"]:
                continue
            rating = row["Risk Rating"].strip()
            if rating not in RATINGS:
                raise CommandError(f"Unknown rating {rating!r}")
            declared = "yes" if row["Victorian CALP Act"] else "no"
            rows.append([" ".join(row["Scientific name"].split()), rating, declared])

        path = settings.DATA_DIR / "weeds" / "2022.csv"
        path.parent.mkdir(exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["name", "rating", "declared"])
            writer.writerows(rows)
        self.stdout.write(self.style.SUCCESS(f"Saved {len(rows)} weeds to {path}"))
