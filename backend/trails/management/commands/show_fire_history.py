from django.core.management.base import BaseCommand, CommandError

from trails.fire_history import get_fire_history
from trails.models import Trail


class Command(BaseCommand):
    help = 'Print the fires that crossed a walk, e.g. show_fire_history "Beeripmo Walk"'

    def add_arguments(self, parser):
        parser.add_argument("name")

    def handle(self, *args, **options):
        trail = Trail.objects.filter(name__iexact=options["name"]).first()
        if trail is None:
            raise CommandError(f"No walk called {options['name']!r}.")

        self.stdout.write(f"{trail.name}: {trail.mapped_length_m / 1000:.1f} km mapped")
        for fire in get_fire_history(trail):
            self.stdout.write(
                f"  {fire['season']}  {fire['type']:<8}  "
                f"{fire['overlap_m'] / 1000:6.1f} km ({fire['overlap_percent']}%)  "
                f"{fire['name'] or 'no name recorded'}"
            )
