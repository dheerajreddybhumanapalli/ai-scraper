import csv
import io

import fakeredis
import pytest
import responses
from django.core.management import call_command

from scraper.models import Job, JobStatus


class StubElastic:
    def __init__(self):
        self.documents = []
        self.created = None
        self.recreated = []

    def index_name(self, slug):
        return f"test-{slug}"

    def ensure_index(self, index, mapping, recreate=False):
        self.created = (index, mapping)
        if recreate:
            self.recreated.append(index)
        return True

    def upsert(self, index, documents, id_fn=None):
        self.documents.extend(documents)
        return len(documents)


@pytest.mark.django_db
@responses.activate
def test_demo_source_end_to_end(monkeypatch):
    monkeypatch.setenv("DEMO_BASE_URL", "https://example.gov")
    responses.add(
        responses.GET,
        "https://example.gov/api/demo/records.csv",
        body=(
            "id,name,amount,date\n"
            '1,Alpha,"$1,000.00",2024-01-15\n'
            "2,Beta,($250.50),2024-02-20\n"
            "3,Gamma,$75,2024-03-01\n"
        ),
        status=200,
        content_type="text/csv",
    )
    call_command("seed_demo", stdout=open("/dev/null", "w"))

    from scraper.agents import service as service_module
    from scraper.services.memory import Memory

    stub = StubElastic()
    monkeypatch.setattr(service_module, "ElasticService", lambda *a, **k: stub)
    monkeypatch.setattr(
        service_module,
        "Memory",
        lambda *a, **k: Memory(client=fakeredis.FakeRedis(decode_responses=True)),
    )

    call_command("run_source", "demo-transactions", stdout=open("/dev/null", "w"))

    job = Job.objects.get(source__slug="demo-transactions")
    assert job.status == JobStatus.COMPLETED
    assert job.result["ingested"] == 3
    assert {doc["name"] for doc in stub.documents} == {"Alpha", "Beta", "Gamma"}
    assert [doc["amount"] for doc in stub.documents] == [1000.0, -250.5, 75.0]
    assert stub.created[0] == "test-demo-transactions"
    assert stub.recreated == ["test-demo-transactions"]
    assert len({doc["_record_id"] for doc in stub.documents}) == 3


@pytest.mark.django_db
def test_demo_seed_is_idempotent():
    call_command("seed_demo", stdout=open("/dev/null", "w"))
    call_command("seed_demo", stdout=open("/dev/null", "w"))
    from scraper.models import Source

    assert Source.objects.count() == 3
    assert set(Source.objects.values_list("slug", flat=True)) == {
        "demo-transactions",
        "demo-vendor-payments",
        "demo-licenses",
    }
    source = Source.objects.get(slug="demo-transactions")
    assert source.steps.count() == 1
    assert source.schema.columns


def test_demo_csv_endpoint_quotes_currency(client):
    response = client.get("/api/demo/records.csv")
    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.content.decode())))
    assert [row["id"] for row in rows] == ["1", "2", "3"]
    assert rows[0]["amount"] == "$1,000.00"
    assert rows[1]["amount"] == "($250.50)"
