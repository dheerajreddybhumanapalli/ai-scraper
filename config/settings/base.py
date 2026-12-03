"""Base settings. Everything environment-specific comes from env vars."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    return env(name, str(default)).lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    try:
        return int(env(name, str(default)))
    except ValueError:
        return default


SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = [h for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "jsoneditor",
    "scraper",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "scraper"),
        "USER": env("POSTGRES_USER", "scraper"),
        "PASSWORD": env("POSTGRES_PASSWORD", "scraper"),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
    }
}

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_URL", "redis://localhost:6379/0"),
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []
MEDIA_URL = "media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Elasticsearch -----------------------------------------------------------
ELASTICSEARCH_URL = env("ELASTICSEARCH_URL", "http://localhost:9200")
ELASTICSEARCH_USERNAME = env("ELASTICSEARCH_USERNAME", "")
ELASTICSEARCH_PASSWORD = env("ELASTICSEARCH_PASSWORD", "")
ES_INDEX_PREFIX = env("ES_INDEX_PREFIX", "records")
# When set, documents are upserted into <dir>/<index>.jsonl instead of a cluster.
# The demo settings point this at a local directory so no services are required.
ES_FALLBACK_DIR = env("ES_FALLBACK_DIR", "")
MEMORY_BACKEND = env("MEMORY_BACKEND", "redis")

# --- LLM ---------------------------------------------------------------------
LLM_API_KEY = env("LLM_API_KEY", "")
LLM_BASE_URL = env("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = env("LLM_MODEL", "gpt-4o-mini")
AGENT_MAX_ITERATIONS = env_int("AGENT_MAX_ITERATIONS", 40)
LLM_MAX_INPUT_CHARS = env_int("LLM_MAX_INPUT_CHARS", 120000)

# --- Celery ------------------------------------------------------------------
CELERY_BROKER_URL = env("REDIS_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = env("REDIS_URL", "redis://localhost:6379/0")
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_TIME_LIMIT = env_int("CELERY_TASK_TIME_LIMIT", 3600)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"

# --- Application -------------------------------------------------------------
SCRAPER_API_KEY = env("SCRAPER_API_KEY", "")
JOB_ROOT = MEDIA_ROOT / "jobs"
HTTP_TIMEOUT = env_int("HTTP_TIMEOUT", 30)
HTTP_RETRIES = env_int("HTTP_RETRIES", 3)

# --- Admin theme (neutral branding only) ------------------------------------
JAZZMIN_SETTINGS = {
    "site_title": "Scraper Admin",
    "site_header": "Scraper Platform",
    "site_brand": "Scraper",
    "welcome_sign": "Configure and run scraping sources",
    "copyright": "Scraper Platform",
    "show_ui_builder": False,
    "icons": {
        "scraper.Source": "fa fa-database",
        "scraper.SourceSchema": "fa fa-table",
        "scraper.Step": "fa fa-list-ol",
        "scraper.Prompt": "fa fa-comment-dots",
        "scraper.Job": "fa fa-tasks",
        "scraper.Transformation": "fa fa-shuffle",
        "scraper.AIPrompt": "fa fa-robot",
        "scraper.Schedule": "fa fa-clock",
        "auth.Group": "fa fa-users",
        "auth.User": "fa fa-user",
    },
    "topmenu_links": [
        {"name": "Home", "url": "admin:index", "permissions": ["auth.view_user"]},
    ],
}
JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "theme": "flatly",
    "dark_mode_theme": "darkly",
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
