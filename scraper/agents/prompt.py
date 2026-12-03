import json

AGENT_SYSTEM_PROMPT = """\
You are a scraping operator. You run one source at a time and complete one step at a time.

Rules:
- Use only the provided tools. Never invent data, URLs or file paths.
- Large payloads live in shared memory. Tools return keys; pass those keys onward.
- Typical flow: fetch (navigate_to_url / http_request / download_file + read_file),
  extract (ai_extract), transform (transform_data), ingest (ingest_data).
- Before ingesting, the records must match the source schema field names exactly.
- If a tool returns an Error, change approach or stop. Do not retry the same call twice.
- When the step's objective is achieved, call finish_step with a one-line summary.
- Keep replies short. Do not paste HTML, record arrays or file contents into messages.
"""


def build_user_prompt(source, step, columns, transformation, memory_keys):
    prompts = [
        {"name": prompt.name, "purpose": prompt.purpose, "text": prompt.prompt}
        for prompt in step.prompts.filter(is_active=True).order_by("order")
    ]
    sections = [
        f"SOURCE: {source.name} ({source.slug})",
        f"CATEGORY: {source.category}",
        f"START URL: {source.start_url}",
        f"DOWNLOAD TYPE: {source.download_type}",
        f"SOURCE CONFIG: {json.dumps(source.config, indent=2, default=str)}",
        "SCHEMA COLUMNS: "
        + json.dumps(
            [
                {
                    "name": c.get("name"),
                    "type": c.get("type", "string"),
                    "key": c.get("key", False),
                }
                for c in columns
            ],
            indent=2,
        ),
        "TRANSFORMATION OPERATIONS: "
        + json.dumps(transformation.operations if transformation else [], indent=2),
        f"CURRENT STEP: {step.order} {step.name} [{step.step_type}]",
        "STEP PROMPTS:\n" + json.dumps(prompts, indent=2, default=str),
        "MEMORY KEYS AVAILABLE: " + json.dumps(memory_keys),
        "Complete this step and call finish_step.",
    ]
    return "\n\n".join(sections)
