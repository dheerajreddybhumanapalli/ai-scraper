import fakeredis
import pytest
import responses

from scraper.agents.service import AgentService
from scraper.models import Job, JobStatus, Source, SourceSchema, Step, StepType
from scraper.services.memory import Memory


class StubElastic:
    def __init__(self):
        self.upserts = []

    def index_name(self, slug):
        return f"test-{slug}"

    def ensure_index(self, index, mapping, recreate=False):
        self.created = (index, mapping)
        return True

    def upsert(self, index, documents, id_fn=None):
        self.upserts.extend(documents)
        return len(documents)


@pytest.mark.django_db
@responses.activate
def test_pipeline_mode_runs_without_llm():
    responses.add(
        responses.GET,
        "https://example.gov/records.json",
        json=[{"id": "1", "amount": "$10"}, {"id": "2", "amount": "$20"}],
    )
    schema = SourceSchema.objects.create(
        name="demo-schema",
        columns=[
            {"name": "id", "type": "string", "key": True},
            {"name": "amount", "type": "currency"},
        ],
    )
    source = Source.objects.create(
        name="Demo",
        start_url="https://example.gov/records.json",
        schema=schema,
        config={
            "pipeline": [
                {"tool": "http_request", "args": {"url": "https://example.gov/records.json"}},
                {
                    "tool": "shared_memory",
                    "args": {
                        "action": "set",
                        "key": "extracted_data",
                        "value": '[{"id": "1", "amount": "$10"}, {"id": "2", "amount": "$20"}]',
                    },
                },
                {"tool": "transform_data", "args": {"operations_json": "[]"}},
                {"tool": "ingest_data", "args": {}},
            ]
        },
    )
    Step.objects.create(source=source, name="run", order=1, step_type=StepType.CUSTOM)
    elastic = StubElastic()
    service = AgentService(
        source,
        memory=Memory(client=fakeredis.FakeRedis(decode_responses=True)),
        elastic=elastic,
    )
    service.run()
    job = Job.objects.get(source=source)
    assert job.status == JobStatus.COMPLETED
    assert job.result["ingested"] == 2
    assert elastic.upserts[0]["amount"] == 10.0
    assert elastic.upserts[0]["id"] == "1"


@pytest.mark.django_db
def test_pipeline_mode_rejects_unknown_tool():
    source = Source.objects.create(
        name="Bad Pipeline",
        start_url="https://example.gov/",
        config={"pipeline": [{"tool": "nope", "args": {}}]},
    )
    Step.objects.create(source=source, name="run", order=1, step_type=StepType.CUSTOM)
    service = AgentService(
        source,
        memory=Memory(client=fakeredis.FakeRedis(decode_responses=True)),
        elastic=StubElastic(),
    )
    with pytest.raises(ValueError, match="unknown tool"):
        service.run()
    assert Job.objects.get(source=source).status == JobStatus.FAILED
