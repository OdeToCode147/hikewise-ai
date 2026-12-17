import shutil

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test import Client

from trails.models import Trail


class Command(BaseCommand):
    help = "Save the map's API replies as files, so the site works without a server."

    def handle(self, *args, **options):
        ids = list(Trail.objects.values_list("source_id", flat=True))
        if not ids:
            raise CommandError("No walks found. Run load_data first.")

        files = {
            "/api/trails/": "trails.json",
            "/api/sections/": "sections.json",
            "/api/fires/": "fires.json",
        }
        for trail_id in ids:
            files |= {
                f"/api/trails/{trail_id}/": f"trails/{trail_id}/detail.json",
                f"/api/trails/{trail_id}/fires/": f"trails/{trail_id}/fires.json",
                f"/api/trails/{trail_id}/gpx/": f"trails/{trail_id}/track.gpx",
            }

        folder = settings.SITE_DATA_DIR
        # Clear old files first, so a walk that was removed does not stay online.
        shutil.rmtree(folder / "trails", ignore_errors=True)
        client = Client(SERVER_NAME="localhost")
        for url, name in files.items():
            response = client.get(url)
            if response.status_code != 200:
                raise CommandError(f"{url} returned {response.status_code}")
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(response.content)
        self.stdout.write(self.style.SUCCESS(f"Saved {len(files)} files to {folder}"))
