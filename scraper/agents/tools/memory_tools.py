import json

from langchain_core.tools import tool

from scraper.agents.context import get_context


@tool
def shared_memory(action: str, key: str = "", value: str = "") -> str:
    """Read or write the job's shared memory across steps.

    action must be one of: set, get, keys, clear.
    For set, value must be JSON text (objects, arrays, strings, numbers).
    Returns JSON text.
    """
    context = get_context()
    memory = context.memory
    job_id = context.job.id
    action = action.lower().strip()
    if action == "set":
        try:
            payload = json.loads(value)
        except json.JSONDecodeError as exc:
            return json.dumps({"error": f"value is not valid JSON: {exc}"})
        memory.set(job_id, key, payload)
        return json.dumps({"stored": key})
    if action == "get":
        default = None
        if value:
            try:
                default = json.loads(value)
            except json.JSONDecodeError:
                default = value
        return json.dumps(memory.get(job_id, key, default), default=str)
    if action == "keys":
        return json.dumps(memory.keys(job_id))
    if action == "clear":
        memory.clear(job_id)
        return json.dumps({"cleared": True})
    return json.dumps({"error": f"unknown action {action!r}"})
