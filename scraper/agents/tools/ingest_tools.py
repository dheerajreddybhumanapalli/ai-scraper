import json

from django.utils import timezone
from langchain_core.tools import tool

from scraper.agents.context import get_context
from scraper.services.schema_types import (
    Column,
    columns_from_specs,
    es_mapping,
    key_for_record,
    record_from_columns,
    to_es_document,
)


def _columns_for(source, records):
    if source.schema is not None:
        specs = source.schema.get_columns()
        if specs:
            return columns_from_specs(specs)
    names = list(records[0].keys()) if records else []
    return [Column(name) for name in names]


@tool
def ingest_data(source_key: str = "transformed_data", recreate_index: bool = False) -> str:
    """Coerce records against the source schema and upsert them into Elasticsearch.

    Document ids are derived from the schema's key columns, so re-running the
    same source updates documents instead of duplicating them.
    """
    context = get_context()
    records = context.memory.get(context.job.id, source_key)
    if not records:
        return f"Error: memory key {source_key!r} is empty; nothing to ingest"
    columns = _columns_for(context.source, records)
    documents = []
    for record in records:
        coerced = record_from_columns(columns, record)
        document = to_es_document(coerced)
        document["_record_id"] = key_for_record(columns, coerced)
        documents.append(document)
    index = context.elastic.index_name(context.source.slug)
    created = context.elastic.ensure_index(index, es_mapping(columns), recreate=recreate_index)
    ingested = context.elastic.upsert(index, documents, id_fn=lambda doc: doc["_record_id"])
    context.counters["ingested"] = ingested
    context.job.result = {
        **(context.job.result or {}),
        "index": index,
        "ingested": ingested,
        "records": len(documents),
        "finished_at": timezone.now().isoformat(),
    }
    context.job.save(update_fields=["result"])
    return json.dumps(
        {
            "index": index,
            "index_created": created,
            "ingested": ingested,
            "records": len(documents),
        }
    )
