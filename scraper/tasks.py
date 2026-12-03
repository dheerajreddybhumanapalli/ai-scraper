import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def run_source_task(source_id):
    from scraper.agents.service import AgentService
    from scraper.models import Source

    source = Source.objects.get(pk=source_id)
    return AgentService(source).run()


@shared_task
def enqueue_due_schedules():
    from scraper.models import Schedule

    now = timezone.now()
    queued = 0
    for schedule in Schedule.objects.filter(is_enabled=True).select_related("source"):
        if not schedule.is_due(now):
            continue
        run_source_task.delay(schedule.source_id)
        schedule.last_run = now
        schedule.next_run = schedule.compute_next(now)
        schedule.save(update_fields=["last_run", "next_run", "updated_at"])
        queued += 1
    logger.info("queued %s scheduled sources", queued)
    return queued
