# GitHub repository metadata

Copy these into the repo's GitHub settings (About panel, gear icon on the repo home
page). They are not stored in git, so they cannot be set from the command line
without a token.

## Description (the "About" text, 350 char limit)

```
Configuration-driven scraping platform: every source is a database row (URL, schema, transform rules, step prompts) executed by a LangGraph agent through 12 tools. Django 5.2 + Celery + Elasticsearch + Redis. Runs with zero services in demo mode.
```

## Topics

```
django  python  langgraph  langchain  ai-agents  llm  web-scraping  etl
data-pipeline  elasticsearch  celery  redis  pytest  docker
```

## Website

Leave empty, or point it at the reviewer's guide:

```
https://github.com/dheerajreddybhumanapalli/ai-scraper/blob/main/docs/REVIEWERS.md
```

## Social preview

Upload `docs/screenshots/sources.png` as the social preview image (Settings →
General → Social preview). It shows the admin with real seeded rows, which reads
better than a logo.

## Suggested pinned-repo blurb (for the profile README)

```
**ai-scraper** — Scraping platform where each source is configuration, not code.
Django + LangGraph agent, deterministic pipeline mode, 56 passing tests, demo runs
with no external services.
```
