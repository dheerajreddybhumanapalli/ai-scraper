"""Zero-dependency demo settings.

SQLite database, in-process cache and memory, and a JSONL sink in place of
Elasticsearch, so the platform runs with nothing installed:

    python manage.py migrate --settings=config.settings.demo
    python manage.py seed_demo --settings=config.settings.demo
    python manage.py runserver --settings=config.settings.demo

Elasticsearch is the deployed system of record; ``ES_FALLBACK_DIR`` makes the demo
write documents to ``demo-index/<index>.jsonl`` with the same upsert-by-id
semantics, and records the mapping next to it. Nothing else is simulated: the HTTP
fetcher, the transformation engine, the schema coercion and the ingest path all run
for real.
"""

from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "demo.sqlite3"}}

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

MEMORY_BACKEND = "local"
ES_FALLBACK_DIR = str(BASE_DIR / "demo-index")
MEDIA_ROOT = BASE_DIR / "media"

LLM_API_KEY = ""
