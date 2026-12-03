# Scraper Platform

A self-contained Django + LangGraph application where every scraping source is
defined as database rows (URL, schema, transformation rules, step prompts) and an
AI agent executes the fetch → extract → transform → validate → ingest workflow
through built-in scraping tools.

## Two execution modes

1. **Agent mode** (default): the LangGraph agent reads the step prompts and calls
   tools in a loop until the step is complete.
2. **Pipeline mode** (`source.config["pipeline"]` present): the same tools run in a
   fixed order with no LLM call. Use it for stable CSV/JSON/Excel endpoints and for
   offline tests/CI. It makes the platform usable without an LLM key.

## Architecture

```
                      ┌──────────────────────────────┐
                      │        Admin / REST API      │
                      │  configure sources, run jobs │
                      └──────────────┬───────────────┘
                                     │ enqueue
                                     ▼
   ┌──────────────┐          ┌───────────────┐         ┌──────────────────┐
   │ Celery beat  │─────────▶│ Celery worker │────────▶│  AgentService    │
   │ (schedules)  │          │ run_source()  │         │  (per source)    │
   └──────────────┘          └───────────────┘         └────────┬─────────┘
                                                                │
                                     ┌──────────────────────────┴───────────────────────┐
                                     ▼                                                  ▼
                          ┌─────────────────────┐                          ┌─────────────────────────┐
                          │  LangGraph agent    │                          │  Deterministic pipeline │
                          │  (LLM + tools loop) │                          │  config["pipeline"]     │
                          └──────────┬──────────┘                          └───────────┬─────────────┘
                                     └───────────────┬─────────────────────────────────┘
                                                     ▼
   ┌───────────┬───────────┬───────────┬────────────┬───────────┬───────────┬───────────┐
   │ navigate  │ http      │ download  │ ai_extract │ transform │ ingest    │ memory    │
   │ (Selenium)│ (requests)│ (file)    │ (LLM)      │ (ops)     │ (ES bulk) │ (Redis)   │
   └───────────┴───────────┴───────────┴────────────┴───────────┴───────────┴───────────┘
```

## Quick start

```bash
cp .env.example .env          # fill LLM_* only if you will run agent-mode sources
make up                       # build and start db, redis, elasticsearch, web, worker, beat
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo
curl -s -X POST http://localhost:8000/api/sources/1/run/ -H "X-API-Key: change-me-api-key"
sleep 5
curl -s "http://localhost:8000/api/jobs/?source=demo-transactions"
curl -s http://localhost:9200/records-demo-transactions/_count
```

## Concepts

| Model | Purpose |
|---|---|
| `Source` | A site/endpoint to scrape: start URL, download type, proxy, config, schema, transformation |
| `Step` | Ordered unit of work for a source (`order` unique per source) |
| `Prompt` | Per-step instruction/prompt rows the agent reads |
| `SourceSchema` | Named set of typed columns; may extend another schema |
| `Transformation` | Declarative JSON operations applied to records |
| `Job` | One row per (source, step); status pending → running → completed/failed |
| `Schedule` | Daily/weekly/monthly cadence driving Celery beat |

## How to add a source

See [docs/ADDING_A_SOURCE.md](docs/ADDING_A_SOURCE.md) for a complete worked example.

## Local development without Docker

Unit tests use SQLite, `fakeredis`, mocked HTTP and a mocked Elasticsearch client —
no external services required:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements/requirements-dev.txt
pytest -q
```

Production runs on Postgres; SQLite is only used by the test settings.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | `insecure-dev-key-change-me` | Django secret |
| `DJANGO_DEBUG` | `false` | Debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated hosts |
| `POSTGRES_*` | `scraper` | Database connection |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis for cache, Celery and agent memory |
| `ELASTICSEARCH_URL` | `http://localhost:9200` | Elasticsearch endpoint |
| `ELASTICSEARCH_USERNAME` / `_PASSWORD` | empty | Optional basic auth |
| `ES_INDEX_PREFIX` | `records` | Index prefix; index is `{prefix}-{source_slug}` |
| `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` | empty / OpenAI / `gpt-4o-mini` | OpenAI-compatible endpoint |
| `AGENT_MAX_ITERATIONS` | `40` | Agent loop cap |
| `LLM_MAX_INPUT_CHARS` | `120000` | Truncation for AI extraction input |
| `SCRAPER_API_KEY` | empty | When set, API requires `X-API-Key` |
| `HTTP_TIMEOUT` / `HTTP_RETRIES` | `30` / `3` | Fetcher behaviour |

## Operations

```bash
make worker       # start a Celery worker
make beat         # start Celery beat (scans due schedules each minute)
make logs         # tail web + worker logs
python manage.py run_source <slug-or-id> [--dry-run]
python manage.py run_all_sources
```

Re-running a source is safe: document IDs are derived from the schema's key
columns, so re-runs upsert instead of duplicating. Inspect `Job.error` and
`Job.result` in the admin when a step fails.

## Security notes

- Set `SCRAPER_API_KEY` in every deployed environment; the run endpoint then
  requires the `X-API-Key` header.
- Admin access uses Django's built-in auth.
- No secrets are committed; `.env.example` contains placeholders only.
