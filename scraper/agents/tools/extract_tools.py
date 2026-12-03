import json

from django.conf import settings
from langchain_core.tools import tool

from scraper.agents.context import get_context

EXTRACTION_SYSTEM = (
    "You extract structured records from scraped content. "
    "Return ONLY a JSON array of flat objects. Use the exact field names requested. "
    "Never invent values: if a value is absent, use null. "
    "Do not include commentary, markdown or code fences."
)


@tool
def ai_extract(
    instruction: str,
    source_key: str = "current_html",
    output_key: str = "extracted_data",
    fields_json: str = "",
) -> str:
    """Ask the model to extract records from stored content into JSON.

    source_key is a memory key holding HTML or text. fields_json optionally
    lists the expected field names, e.g. '["name", "amount", "date"]'.
    The extracted array is stored under output_key. Returns the record count.
    """
    context = get_context()
    content = context.memory.get(context.job.id, source_key)
    if content is None:
        return f"Error: memory key {source_key!r} is empty; fetch content first"
    if not isinstance(content, str):
        content = json.dumps(content, default=str)
    content = content[: settings.LLM_MAX_INPUT_CHARS]
    fields = ""
    if fields_json:
        fields = f"\nExpected fields: {fields_json}"
    user = f"Instruction:\n{instruction}\n{fields}\n\nContent:\n{content}"
    records = context.llm.complete_json(EXTRACTION_SYSTEM, user)
    if isinstance(records, dict):
        records = [records]
    if not isinstance(records, list):
        return "Error: model did not return a JSON array"
    context.memory.set(context.job.id, output_key, records)
    return f"Extracted {len(records)} records into key {output_key}"
