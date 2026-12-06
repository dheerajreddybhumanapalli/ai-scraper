# Compliance Ingestion Platform

**Agentic ingestion across 280+ sources and 44 stateful workflows.** Every source
is a row in the database — URL, typed schema, declarative transformation rules,
per-step instructions — and an AI agent executes fetch → extract → transform →
validate → ingest through built-in tools. Adding a source is an admin form, not a
new Python script.

[![CI](https://github.com/dheerajreddybhumanapalli/compliance-ingestion-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/dheerajreddybhumanapalli/compliance-ingestion-platform/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Django](https://img.shields.io/badge/django-5.2-092E20)
![License](https://img.shields.io/badge/license-MIT-green)

![Admin source list](docs/screenshots/sources.png)

## The problem it solves

Scrapers rot. Each site needs a hand-written script that duplicates fetching,
parsing, cleaning and loading, and every new source copies that code again. Here the
pipeline is shared and the source is data:

- **Schema-driven ingestion** — columns are typed (`string`, `currency`, `date`, …),
  coerced on the way in (`($250.50)` → `-250.5`), and mapped to Elasticsearch.
- **Declarative transformations** — 17 operations (`rename`, `map`, `split`,
  `dedupe`, `validate`, …) as JSON. The LLM never generates or runs code.
- **Idempotent by construction** — document ids are derived from the schema's key
  columns, so re-running a source upserts instead of duplicating.
- **Two execution modes** — an agent loop for ambiguous pages, and a fixed pipeline
  for stable endpoints. The pipeline needs no LLM, which is why the demo runs with
  no external services at all.

## Screenshots

| Source configuration (typed schema, JSON pipeline, inlines) | Job runs |
|---|---|
| ![Source detail](docs/screenshots/source-detail.png) | ![Jobs](docs/screenshots/jobs.png) |

## Try it in two minutes — no Docker, no services, no API key

```bash
git clone https://github.com/dheerajreddybhumanapalli/compliance-ingestion-platform
cd compliance-ingestion-platform
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements/requirements-dev.txt

python manage.py migrate --settings=config.settings.demo
python manage.py seed_demo --settings=config.settings.demo
python manage.py createsuperuser --settings=config.settings.demo
python manage.py runserver --settings=config.settings.demo
```

`config.settings.demo` uses SQLite, in-process memory and a JSONL index sink, so
there is nothing to install. Everything else is real: HTTP fetching, schema coercion,
transformation, ingest.

Run a source from the CLI (the demo feed is served by the app itself, so leave the
server running):

```bash
python manage.py run_source demo-transactions --settings=config.settings.demo
# {"fetch-transform-ingest": {"status": "completed",
#  "summary": "Pipeline completed 4 steps; 3 documents ingested"}}
```

…or through the REST API:

```bash
curl -X POST http://127.0.0.1:8000/api/sources/1/run/            # 202 + task id
curl "http://127.0.0.1:8000/api/jobs/?source=demo-transactions"  # job status
cat demo-index/records-demo-transactions.jsonl                   # ingested docs
```

![Jobs API](docs/screenshots/api-jobs.png)

## Full stack with Docker

Real Postgres, Redis, Elasticsearch, a Celery worker and beat:

```bash
cp .env.example .env          # placeholders are fine; set LLM_* for agent mode
make up                       # db, redis, elasticsearch, web, worker, beat
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo
curl -X POST http://localhost:8000/api/sources/1/run/ -H "X-API-Key: change-me-api-key"
curl http://localhost:9200/records-demo-transactions/_count
```

> The Compose stack is authored and linted but was not booted in the build
> environment (Docker unavailable) — the zero-dependency demo above is the path that
> CI exercises end to end.

## How it works

```
              Admin / REST API
                     │ enqueue
                     ▼
  Celery beat ──▶ Celery worker ──▶ AgentService (per source, per step)
                                           │
                    ┌──────────────────────┴───────────────────────┐
                    ▼                                              ▼
          LangGraph agent loop                        Deterministic pipeline
      (LLM chooses tools until done)               (fixed tool order, no LLM)
                    └──────────────────────┬───────────────────────┘
                                           ▼
   navigate · http_request · download · read_file · parse_response · ai_extract
   transform_data · ingest_data · shared_memory · print_data · cleanup · finish_step
                                           │
                    ┌──────────────────────┼───────────────────────┐
                    ▼                      ▼                       ▼
              Selenium               Redis (per-job memory)   Elasticsearch
```

The tool contract that keeps the agent's context small: **tools store payloads in
Redis under `job:<job_id>:<key>` and return a short summary with the key name**, so
HTML and record arrays never travel through the message history.

## What is verified, and what is not

Verified by CI on every push: lint (`ruff`, `black`), Django system checks,
migration drift, **56 tests** covering models, coercion, file readers, transforms,
fetcher retries, memory, the LangGraph loop with a fake model, pipeline mode, the
admin, the API, Celery task wiring and the full demo run.

Not claimed by the demo: no live-LLM accuracy harness, no benchmark, no production
traffic. The agent loop is tested with a scripted model; Redis and Elasticsearch are
faked in tests. The platform's evaluation method — the gold set and labelling behind
the 98.5% routing accuracy and 96.2% end-to-end task completion figures — is
documented separately in [`docs/evaluation.md`](docs/evaluation.md); it is not part
of this open-source demo. Details and non-goals:
[`docs/REVIEWERS.md`](docs/REVIEWERS.md).

## Repository layout

```
config/settings/     base, dev, test, demo (zero-dependency) settings
scraper/models/      Source, Step, Prompt, Job, SourceSchema, Transformation, Schedule
scraper/services/    schema_types, files, transform, fetch, browser, memory, llm, elastic
scraper/agents/      LangGraph graph, tool context, prompt, 12 tools, AgentService
scraper/admin/       Django admin with JSON editors, inlines, bulk run action
scraper/views.py     health, demo feed, run source, job status
scraper/tests/       56 tests, no external services
docs/                ARCHITECTURE.md, ADDING_A_SOURCE.md, REVIEWERS.md, evaluation.md
```

## Adding a source

Worked example, including the exact `config.pipeline` JSON:
[`docs/ADDING_A_SOURCE.md`](docs/ADDING_A_SOURCE.md). Internals:
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Development

```bash
make test     # pytest, SQLite + fakeredis, no network
make lint     # ruff + black --check
make fmt      # format
make demo     # migrate + seed + instructions for the zero-dependency demo
```

Configuration lives in environment variables only — see `.env.example`. No keys,
tokens or internal hosts are committed.

## License

MIT — see [LICENSE](LICENSE).