import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("scraper")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "scan-due-schedules": {
        "task": "scraper.tasks.enqueue_due_schedules",
        "schedule": crontab(minute="*"),
    },
}
