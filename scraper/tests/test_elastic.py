from scraper.services import elastic as elastic_module
from scraper.services.elastic import ElasticService


class FakeIndices:
    def __init__(self):
        self.created = []
        self.deleted = []

    def exists(self, index):
        return index in self.created

    def create(self, index, mappings, settings):
        self.created.append(index)

    def delete(self, index):
        self.deleted.append(index)


class FakeClient:
    def __init__(self):
        self.indices = FakeIndices()

    def count(self, index):
        return {"count": 3}


def test_index_name_and_create(monkeypatch):
    service = ElasticService(client=FakeClient(), prefix="rec")
    assert service.index_name("demo") == "rec-demo"
    assert service.ensure_index("rec-demo", {"properties": {}}) is True
    assert service.ensure_index("rec-demo", {"properties": {}}) is False
    assert service.ensure_index("rec-demo", {"properties": {}}, recreate=True) is True
    assert service.client.indices.deleted == ["rec-demo"]


def test_bulk_upsert_uses_id_function(monkeypatch):
    captured = {}

    def fake_bulk(client, actions, refresh, raise_on_error):
        captured["actions"] = actions
        return len(actions), []

    monkeypatch.setattr(elastic_module.helpers, "bulk", fake_bulk)
    service = ElasticService(client=FakeClient())
    count = service.upsert(
        "rec-demo", [{"a": 1}, {"a": 2}], id_fn=lambda doc: f"id-{doc['a']}"
    )
    assert count == 2
    assert captured["actions"][0]["_id"] == "id-1"
    assert captured["actions"][1]["_source"] == {"a": 2}