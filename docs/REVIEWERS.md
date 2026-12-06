# Reviewer's guide

This is a portfolio project: a scraping platform where every source is database
rows, not a hand-written script. This page is the fastest way to judge it.

## 60-second path

```bash
git clone https://github.com/dheerajreddybhumanapalli/compliance-ingestion-platform
cd compliance-ingestion-platform
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements/requirements-dev.txt
pytest -q                      # 56 tests, no services, no network
```

Then run the app with nothing installed (no Postgres, Redis, Elasticsearch or LLM key):

```bash
python manage.py migrate --settings=config.settings.demo
python manage.py seed_demo --settings=config.settings.demo
python manage.py createsuperuser --settings=config.settings.demo
python manage.py runserver --settings=config.settings.demo
```

Open http://127.0.0.1:8000/admin/, then run a source:

```bash
python manage.py run_source demo-transactions --settings=config.settings.demo
```

The same thing over HTTP, with the API:

```bash
curl -X POST http://127.0.0.1:8000/api/sources/1/run/
curl http://127.0.0.1:8000/api/jobs/?source=demo-transactions
cat demo-index/records-demo-transactions.jsonl
```

## What to read, in order

1. `scraper/models/` — the whole domain: Source, Step, Prompt, Job, SourceSchema,
   Transformation, Schedule. A source is configuration, not code.
2. `scraper/agents/service.py` — the two execution modes in one file: the LangGraph
   agent loop and the deterministic pipeline runner.
3. `scraper/agents/tools/` — the 12 tools the agent can call. Note the contract:
   tools return short summaries and store payloads in Redis under
   `job:<job_id>:<key>`.
4. `scraper/services/schema_types.py` — typed columns, value coercion
   (`($250.50)` → `-250.5`), Elasticsearch mappings, deterministic document ids.
5. `scraper/services/transform.py` — declarative operations, no generated code.
6. `scraper/tests/test_e2e_demo.py` — the end-to-end run that CI executes.

## What is genuinely implemented

| Capability | Where | Verified by |
|---|---|---|
| Source/step/schema/transformation modelling | `scraper/models/` | `test_models.py` |
| Typed coercion + ES mappings + record ids | `scraper/services/schema_types.py` | `test_schema_types.py` |
| CSV/JSON/JSONL/XLSX/PDF/HTML readers | `scraper/services/files.py` | `test_files.py` |
| 17 declarative transform operations | `scraper/services/transform.py` | `test_transform.py` |
| HTTP fetcher with retries and backoff | `scraper/services/fetch.py` | `test_fetch.py` |
| Selenium browser wrapper | `scraper/services/browser.py` | `test_browser.py` |
| Redis-backed per-job memory | `scraper/services/memory.py` | `test_memory.py` |
| LangGraph agent + tool loop | `scraper/agents/` | `test_agent_graph.py` |
| Pipeline mode (no LLM call) | `scraper/agents/service.py` | `test_agent_service.py`, `test_e2e_demo.py` |
| Elasticsearch bulk upsert by id | `scraper/services/elastic.py` | `test_elastic.py` |
| Admin, inlines, JSON editors, run action | `scraper/admin/` | `test_commands.py` |
| REST API with optional API key | `scraper/views.py` | `test_api.py` |
| Celery tasks + due-schedule scan | `scraper/tasks.py` | `test_schedule.py` |
| Zero-dependency demo mode | `config/settings/demo.py` | `test_offline_mode.py` |

## What is deliberately not claimed

- **No live Elasticsearch or Redis in tests.** CI uses SQLite, `fakeredis`, mocked
  HTTP and a JSONL index sink. The Docker Compose stack runs the real services but
  has not been booted in this environment (Docker was unavailable while building),
  so treat `docker-compose.yml` as authored-but-unverified.
- **Agent mode has not been run against a live model here.** Its loop is covered by
  a fake model that emits tool calls (`test_agent_graph.py`), and its prompt/routing
  is exercised, but no accuracy or success-rate claim is made for real LLMs.
- **No scheduler daemon ran.** `Schedule.is_due`/`compute_next` are unit-tested; the
  beat entry point is wired (`scan-due-schedules`) but not exercised live.
- **Not hardened for multi-tenancy.** Admin auth only, one optional API key, no
  per-user source scoping.
- **Transformations are never LLM-generated.** That is a design constraint: the LLM
  chooses *what* to call, not what code to run.

## Design decisions worth arguing about

- **One Job row per (source, step), unique together.** Re-running a source updates
  its jobs instead of appending an audit trail — simpler state, less history.
- **Payloads live in Redis, not in the message history.** Keeps the agent's context
  small and makes tools composable.
- **Deterministic document ids** from the schema's key columns, so re-runs upsert.
  Collisions on a bad key definition silently overwrite — the schema is the contract.
- **Pipeline mode exists** so the platform is testable and usable without an LLM,
  which is also why the demo can run with zero services.
