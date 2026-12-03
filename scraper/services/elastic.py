import json
from pathlib import Path

from django.conf import settings
from elasticsearch import Elasticsearch, helpers


class ElasticService:
    """Bulk index management.

    When ``sink_dir`` is set the service runs offline: documents are upserted into
    ``<sink_dir>/<index>.jsonl`` instead of a cluster. The demo settings use this so
    the whole pipeline can be exercised without Elasticsearch installed.
    """

    def __init__(self, url=None, username="", password="", prefix=None, client=None, sink_dir=None):
        self.sink_dir = Path(sink_dir) if sink_dir else None
        if self.sink_dir is not None:
            self.sink_dir.mkdir(parents=True, exist_ok=True)
            self.client = None
        elif client is not None:
            self.client = client
        else:
            kwargs = {"hosts": [url or settings.ELASTICSEARCH_URL]}
            if username:
                kwargs["basic_auth"] = (username, password)
            self.client = Elasticsearch(**kwargs)
        self.prefix = prefix or settings.ES_INDEX_PREFIX

    def index_name(self, source_slug):
        return f"{self.prefix}-{source_slug}"

    def _path(self, index):
        assert self.sink_dir is not None
        return self.sink_dir / f"{index}.jsonl"

    def _mapping_path(self, index):
        assert self.sink_dir is not None
        return self.sink_dir / f"{index}.mapping.json"

    def ensure_index(self, index, mapping, recreate=False):
        if self.sink_dir is not None:
            path = self._path(index)
            existed = path.exists()
            if existed and not recreate:
                return False
            if existed:
                path.unlink()
            path.touch()
            self._mapping_path(index).write_text(json.dumps(mapping, indent=2))
            return True
        client = self.client
        assert client is not None
        if client.indices.exists(index=index):
            if not recreate:
                return False
            client.indices.delete(index=index)
        client.indices.create(
            index=index,
            mappings=mapping,
            settings={"number_of_shards": 1, "number_of_replicas": 0},
        )
        return True

    def upsert(self, index, documents, id_fn=None):
        if self.sink_dir is not None:
            return self._upsert_local(index, documents, id_fn)
        actions = []
        for document in documents:
            action = {"_op_type": "index", "_index": index, "_source": document}
            if id_fn is not None:
                action["_id"] = id_fn(document)
            actions.append(action)
        if not actions:
            return 0
        client = self.client
        assert client is not None
        succeeded, _errors = helpers.bulk(client, actions, refresh=True, raise_on_error=False)
        return succeeded

    def _upsert_local(self, index, documents, id_fn):
        path = self._path(index)
        stored = {}
        if path.exists():
            for line in path.read_text().splitlines():
                if not line.strip():
                    continue
                document = json.loads(line)
                stored[self._local_id(document, id_fn)] = document
        for document in documents:
            stored[self._local_id(document, id_fn)] = document
        lines = [json.dumps(document, default=str) for document in stored.values()]
        path.write_text("\n".join(lines) + ("\n" if lines else ""))
        return len(documents)

    @staticmethod
    def _local_id(document, id_fn):
        if id_fn is not None:
            return id_fn(document)
        return document.get("_record_id") or json.dumps(document, sort_keys=True, default=str)

    def count(self, index):
        if self.sink_dir is not None:
            path = self._path(index)
            if not path.exists():
                return 0
            return len([line for line in path.read_text().splitlines() if line.strip()])
        client = self.client
        assert client is not None
        return int(client.count(index=index)["count"])
