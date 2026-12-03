import json

from django.core.management.base import BaseCommand, CommandError

from scraper.agents.service import AgentService
from scraper.models import Source


class Command(BaseCommand):
    help = "Run one source by id or slug."

    def add_arguments(self, parser):
        parser.add_argument("identifier", help="Source id or slug")
        parser.add_argument("--dry-run", action="store_true", help="Validate configuration only")

    def handle(self, *args, **options):
        identifier = options["identifier"]
        source = Source.objects.filter(slug=identifier).first()
        if source is None and identifier.isdigit():
            source = Source.objects.filter(pk=int(identifier)).first()
        if source is None:
            raise CommandError(f"Source {identifier!r} not found")
        if options["dry_run"]:
            self.stdout.write(
                json.dumps(
                    {
                        "source": source.slug,
                        "steps": list(
                            source.steps.filter(is_active=True).values_list("name", flat=True)
                        ),
                        "pipeline_mode": source.is_pipeline_mode,
                    },
                    indent=2,
                )
            )
            return
        results = AgentService(source).run()
        self.stdout.write(json.dumps(results, indent=2, default=str))
