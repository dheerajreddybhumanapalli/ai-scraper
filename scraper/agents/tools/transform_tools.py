import json

from langchain_core.tools import tool

from scraper.agents.context import get_context
from scraper.services.transform import apply_operations


@tool
def transform_data(
    operations_json: str,
    source_key: str = "extracted_data",
    output_key: str = "transformed_data",
) -> str:
    """Apply declarative operations to records in memory.

    operations_json is a JSON array of operation objects, for example
    [{"operation": "rename", "from": "Name", "to": "name"},
     {"operation": "map", "column": "amount", "type": "currency"}].
    The result is stored under output_key and the row count is returned.
    """
    context = get_context()
    records = context.memory.get(context.job.id, source_key)
    if records is None:
        return f"Error: memory key {source_key!r} is empty"
    try:
        operations = json.loads(operations_json)
    except json.JSONDecodeError as exc:
        return f"Error: operations_json is not valid JSON: {exc}"
    if isinstance(operations, dict):
        operations = operations.get("operations", [])
    try:
        result = apply_operations(records, operations)
    except ValueError as exc:
        return f"Error: {exc}"
    context.memory.set(context.job.id, output_key, result)
    return f"Transformed {len(records)} rows into {len(result)} rows in key {output_key}"
