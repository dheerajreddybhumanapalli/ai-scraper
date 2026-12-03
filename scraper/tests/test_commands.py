import fakeredis
import pytest
import responses
from django.core.management import call_command

from scraper.models import Job, JobStatus, Source, Step, StepType


class StubElastic:
    def index_name(self, slug):
        return f"test-{slug}"

    def ensure_index(self, *args, **kwargs):
        return True

    def upsert(self, index, documents, id_fn=None):
        return len(documents)


@pytest.fixture
def stub_services(monkeypatch):
    from scraper.agents import service as service_module
    from scraper.services.memory import Memory

    monkeypatch.setattr(service_module, "ElasticService", lambda *a, **k: StubElastic())
    monkeypatch.setattr(
        service_module,
        "Memory",
        lambda *a, **k: Memory(client=fakeredis.FakeRedis(decode_responses=True)),
    )


@pytest.mark.django_db
@responses.activate
def test_run_source_command_pipeline(stub_services):
    responses.add(
        responses.GET, "https://example.gov/data.json", json=[{"id": "1", "amount": "$5"}]
    )
    source = Source.objects.create(
        name="CLI Demo",
        start_url="https://example.gov/data.json",
        config={
            "pipeline": [
                {"tool": "http_request", "args": {"url": "https://example.gov/data.json"}},
                {"tool": "parse_response", "args": {}},
                {"tool": "transform_data", "args": {"operations_json": "[]"}},
                {"tool": "ingest_data", "args": {}},
            ]
        },
    )
    Step.objects.create(source=source, name="run", order=1, step_type=StepType.CUSTOM)

    call_command("run_source", "cli-demo", stdout=open("/dev/null", "w"))
    assert Job.objects.get(source=source).status == JobStatus.COMPLETED


@pytest.mark.django_db
def test_run_source_dry_run(capsys):
    source = Source.objects.create(name="Dry", start_url="https://example.gov/")
    Step.objects.create(source=source, name="run", order=1)
    call_command("run_source", "dry", "--dry-run")
    out = capsys.readouterr().out
    assert '"pipeline_mode": false' in out


@pytest.mark.django_db
def test_run_source_missing_raises():
    from django.core.management.base import CommandError

    with pytest.raises(CommandError):
        call_command("run_source", "does-not-exist")


@pytest.mark.django_db
def test_run_all_sources_reports_failures(stub_services, capsys):
    bad = Source.objects.create(
        name="No Steps",
        start_url="https://example.gov/",
    )
    call_command("run_all_sources")
    out = capsys.readouterr().out
    assert bad.slug in out
    assert "error" in out


@pytest.mark.django_db
def test_admin_pages_load(client, django_user_model):
    user = django_user_model.objects.create_superuser("admin", "admin@example.com", "password")
    client.force_login(user)
    for url in (
        "/admin/scraper/source/",
        "/admin/scraper/job/",
        "/admin/scraper/sourceschema/",
        "/admin/scraper/transformation/",
        "/admin/scraper/aiprompt/",
    ):
        assert client.get(url).status_code == 200
