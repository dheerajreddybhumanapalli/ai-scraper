from django.conf import settings
from elasticsearch import Elasticsearch, helpers


class ElasticService:
    def __init__(self, url=None, username="", password="", prefix=None, client=None):
        if client is not None:
            self.client = client
        else:
            kwargs = {"hosts": [url or settings.ELASTICSEARCH_URL]}
            if username:
                kwargs["basic_auth"] = (username, password)
            self.client = Elasticsearch(**kwargs)
        self.prefix = prefix or settings.ES_INDEX_PREFIX

    def index_name(self, source_slug):
        return f"{self.prefix}-{source_slug}"

    def ensure_index(self, index, mapping, recreate=False):
        if self.client.indices.exists(index=index):
            if not recreate:
                return False
            self.client.indices.delete(index=index)
        self.client.indices.create(
            index=index,
            mappings=mapping,
            settings={"number_of_shards": 1, "number_of_replicas": 0},
        )
        return True

    def upsert(self, index, documents, id_fn=None):
        actions = []
        for document in documents:
            action = {"_op_type": "index", "_index": index, "_source": document}
            if id_fn is not None:
                action["_id"] = id_fn(document)
            actions.append(action)
        if not actions:
            return 0
        succeeded, _errors = helpers.bulk(
            self.client, actions, refresh=True, raise_on_error=False
        )
        return succeeded

    def count(self, index):
        return int(self.client.count(index=index)["count"])