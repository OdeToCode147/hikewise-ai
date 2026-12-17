import json

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from assistant.documents import LICENCE, PAGES, PUBLISHER, fetch_page


class Command(BaseCommand):
    help = "Download the official advice pages into a dated file."

    def handle(self, *args, **options):
        fetched_at = timezone.localtime()
        pages = [fetch_page(url) for url in PAGES]

        folder = settings.DATA_DIR / "documents"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{fetched_at.date().isoformat()}.json"
        path.write_text(
            json.dumps(
                {
                    "fetched_at": fetched_at.isoformat(),
                    "publisher": PUBLISHER,
                    "licence": LICENCE,
                    "pages": pages,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        self.stdout.write(self.style.SUCCESS(f"Saved {len(pages)} pages to {path}"))
