import json
import os

from django.core.management.base import BaseCommand

from scraper.models import (
    AIPrompt,
    Frequency,
    Prompt,
    PromptPurpose,
    Schedule,
    Source,
    SourceSchema,
    Step,
    StepType,
    Transformation,
)

SCHEMA_COLUMNS = [
    {"name": "id", "type": "string", "key": True, "doc": "Stable identifier"},
    {"name": "name", "type": "string", "doc": "Entity name"},
    {"name": "amount", "type": "currency"},
    {"name": "date", "type": "date"},
]

OPERATIONS = [
    {"operation": "strip", "columns": ["name"]},
    {"operation": "map", "column": "amount", "type": "currency"},
    {"operation": "map", "column": "date", "type": "date"},
    {"operation": "validate", "required": ["id", "name", "amount"]},
    {"operation": "dedupe", "columns": ["id"]},
    {"operation": "sort", "by": ["id"]},
]

STEP_PROMPT = """\
Fetch the CSV at the source start URL, parse it into records, apply the
configured transformation operations, then ingest the result. The pipeline
config already encodes these calls; when running in agent mode perform them
in the same order. Report the number of ingested documents and finish.
"""

# (name, slug, category, schedule frequency)
DEMO_SOURCES = [
    ("Demo Campaign Contributions", "demo-transactions", "campaign_finance", Frequency.DAILY),
    ("Demo Vendor Payments", "demo-vendor-payments", "misc", Frequency.WEEKLY),
    ("Demo Liquor Licenses", "demo-licenses", "licenses", Frequency.MONTHLY),
]


class Command(BaseCommand):
    help = "Create or update the demo sources used for smoke tests and screenshots."

    def handle(self, *args, **options):
        base_url = os.environ.get("DEMO_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
        csv_url = f"{base_url}/api/demo/records.csv"

        transformation, _ = Transformation.objects.update_or_create(
            name="demo-normalize",
            defaults={
                "description": "Trim names, coerce money and dates",
                "operations": OPERATIONS,
            },
        )
        ai_prompt, _ = AIPrompt.objects.update_or_create(
            name="demo-guidance",
            defaults={
                "content": "Extract one record per row. Preserve the id column exactly.",
                "description": "Reusable extraction guidance for the demo sources.",
            },
        )

        for name, slug, category, frequency in DEMO_SOURCES:
            schema, _ = SourceSchema.objects.update_or_create(
                name=f"{slug}-schema",
                defaults={"schema_type": "generic", "columns": SCHEMA_COLUMNS},
            )
            source, _ = Source.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "start_url": csv_url,
                    "category": category,
                    "download_type": "csv",
                    "schema": schema,
                    "transformation": transformation,
                    "ai_prompt": ai_prompt,
                    "config": {
                        "periodic": True,
                        "pipeline": [
                            {"tool": "http_request", "args": {"url": csv_url}},
                            {"tool": "parse_response", "args": {}},
                            {
                                "tool": "transform_data",
                                "args": {"operations_json": json.dumps(OPERATIONS)},
                            },
                            {"tool": "ingest_data", "args": {"recreate_index": True}},
                        ],
                    },
                },
            )
            step, _ = Step.objects.update_or_create(
                source=source,
                order=1,
                defaults={"name": "fetch-transform-ingest", "step_type": StepType.CUSTOM},
            )
            Prompt.objects.update_or_create(
                step=step,
                order=1,
                defaults={
                    "name": "objective",
                    "prompt": STEP_PROMPT,
                    "purpose": PromptPurpose.INSTRUCTION,
                },
            )
            Schedule.objects.update_or_create(
                source=source,
                defaults={"frequency": frequency, "is_enabled": False},
            )
            self.stdout.write(self.style.SUCCESS(f"Demo source ready: {source.slug} -> {csv_url}"))
