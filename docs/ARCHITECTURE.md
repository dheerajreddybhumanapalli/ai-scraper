# Architecture

## Run lifecycle

1. `AgentService(source).run()` loads active steps ordered by `order`.
2. For each step it calls `Job.objects.get_or_create(source, step)` (unique
   together) and sets the job to `running`, recording an output directory under
   `MEDIA_ROOT/jobs/<job_id>/`.
3. A `ToolContext` is installed in a `contextvars.ContextVar` so tools can reach the
   job, source, memory, fetcher, browser, Elasticsearch and LLM clients without
   global state.
4. Depending on `source.is_pipeline_mode`, the run executes the LangGraph agent or
   the deterministic pipeline.
5. On success the job becomes `completed` with the step summary; on failure it
   becomes `failed` and the exception propagates so the run stops.

## Agent graph

`AgentGraph` builds a two-node LangGraph `StateGraph`:

- `agent` invokes the LLM bound to the tool set.
- `tools` executes the tool calls from the last message.
- Routing loops `agent → tools → agent` until the model calls no tools, or the
  `finish_step` tool flips `ToolContext.finished`, or `AGENT_MAX_ITERATIONS` is
  reached.

## Tool contract

Tools are the only way the agent touches the outside world. Two rules keep the
context window small:

1. **Store payloads, return summaries.** HTML, response bodies and record arrays
   live in Redis under `job:<job_id>:<key>`; the tool returns a short string with
   the key name and a count.
2. **Fail loudly on data errors.** Pipeline mode treats any tool result beginning
   with `Error` as a hard failure.

Tools: `shared_memory`, `print_data`, `navigate_to_url`, `http_request`,
`download_file`, `read_file`, `parse_response`, `ai_extract`, `transform_data`,
`ingest_data`, `cleanup`, `finish_step`.

## Schema and coercion

`SourceSchema.columns` is a JSON list of column specs. `get_columns()` deep-merges
the base chain so a child schema overrides by name while keeping order.
`schema_types.columns_from_specs` turns specs into typed `Column` objects that
coerce raw values (`Currency`, `Date`, `Boolean`, …) and produce Elasticsearch
mappings. `key_for_record` hashes the key columns into a deterministic document id.

## Transformation engine

`transform.apply_operations` runs a list of declarative operations over a record
list. Unknown operations raise `ValueError` so a bad config fails loudly. There is
no LLM-generated code in this layer.

## Storage and scheduling

- **Elasticsearch** is the system of record: index `{ES_INDEX_PREFIX}-{source_slug}`,
  explicit mapping from the schema, bulk upsert by document id.
- **Redis** is shared working memory between tool calls and steps.
- **Celery beat** runs `enqueue_due_schedules` every minute; `Schedule.is_due`
  decides, `compute_next` advances the cadence, and `run_source_task` enqueues the
  run.
