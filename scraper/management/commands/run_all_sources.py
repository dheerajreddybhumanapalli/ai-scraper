import json

from django.core.management.base import BaseCommand

from scraper.agents.service import AgentService
from scraper.models import Source


class Command(BaseCommand):
    help = "Run every active source. Failures are reported and do not stop the run."

    def handle(self, *args, **options):
        report = {}
        for source in Source.objects.filter(is_active=True):
            try:
                report[source.slug] = AgentService(source).run()
            except Exception as exc:
                report[source.slug] = {"error": f"{type(exc).__name__}: {exc}"}
        self.stdout.write(json.dumps(report, indent=2, default=str))
