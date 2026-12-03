import json

import pytest
import responses
from django.test import override_settings

from scraper.services.elastic import ElasticService
from scraper.services.memory import LocalClient, Memory

MAPPING = {"properties": {"id": {"type": "keyword"}, "amount": {"type": "double"}}}


def test_local_sink_upserts_by_id_and_records_mapping(tmp_path):
    service = ElasticService(prefix="demo", sink_dir=tmp_path)
    index = service.index_name("transactions")

    assert service.ensure_index(index, MAPPING, recreate=True) is True
    assert service.ensure_index(index, MAPPING) is False

    assert service.upsert(index, [{"_record_id": "a", "amount": 1.0}]) == 1
    assert service.upsert(index, [{"_record_id": "a", "amount": 2.0}]) == 1

    stored = [json.loads(line) for line in (tmp_path / f"{index}.jsonl").read_text().splitlines()]
    assert stored == [{"_record_id": "a", "amount": 2.0}]
    assert service.count(index) == 1
    assert json.loads((tmp_path / f"{index}.mapping.json").read_text()) == MAPPING

    service.upsert(index, [{"_record_id": "b", "amount": 3.0}])
    assert service.count(index) == 2

    assert service.ensure_index(index, MAPPING, recreate=True) is True
    assert service.count(index) == 0


def test_memory_local_backend_behaves_like_redis(settings):
    settings.MEMORY_BACKEND = "local"
    memory = Memory()

    assert isinstance(memory.client, LocalClient)
    memory.set(1, "rows", [{"a": 1}])
    memory.set(1, "other", {"b": 2})
    assert memory.get(1, "rows") == [{"a": 1}]
    assert memory.keys(1) == ["other", "rows"]
    assert memory.get(1, "missing", default="x") == "x"

    memory.delete(1, "rows")
    assert memory.keys(1) == ["other"]

    memory.clear(1)
    assert memory.keys(1) == []


@pytest.mark.django_db
@responses.activate
@override_settings(
    ES_FALLBACK_DIR=None,
    MEMORY_BACKEND="local",
    ES_INDEX_PREFIX="demo-records",
    LLM_API_KEY="",
)
def test_demo_settings_run_without_any_external_service(monkeypatch, tmp_path, settings):
    """The demo settings path: real fetcher, real transform, local memory and sink."""
    settings.ES_FALLBACK_DIR = str(tmp_path / "index")
    monkeypatch.setenv("DEMO_BASE_URL", "https://example.gov")
    responses.add(
        responses.GET,
        "https://example.gov/api/demo/records.csv",
        body=(
            "id,name,amount,date\n"
            '1,Alpha,"$1,000.00",2024-01-15\n'
            "2,Beta,($250.50),2024-02-20\n"
        ),
        status=200,
        content_type="text/csv",
    )

    from django.core.management import call_command

    call_command("seed_demo", stdout=open("/dev/null", "w"))
    call_command("run_source", "demo-transactions", stdout=open("/dev/null", "w"))

    stored = (tmp_path / "index" / "demo-records-demo-transactions.jsonl").read_text()
    documents = [json.loads(line) for line in stored.splitlines()]
    assert [doc["name"] for doc in documents] == ["Alpha", "Beta"]
    assert [doc["amount"] for doc in documents] == [1000.0, -250.5]
