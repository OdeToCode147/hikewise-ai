import json
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from assistant.documents import load_documents
from assistant.models import Passage


class Command(BaseCommand):
    help = "Load the newest downloaded advice pages into the database."

    def handle(self, *args, **options):
        files = sorted((settings.DATA_DIR / "documents").glob("*.json"))
        if not files:
            raise CommandError("No documents found. Run fetch_documents first.")
        data = json.loads(files[-1].read_text(encoding="utf-8"))

        load_documents(data["pages"], datetime.fromisoformat(data["fetched_at"]))
        self.stdout.write(
            self.style.SUCCESS(
                f"Loaded {len(data['pages'])} pages as {Passage.objects.count()} passages."
            )
        )
