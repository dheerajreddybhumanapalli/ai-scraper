from datetime import timedelta

import pytest
from django.utils import timezone

from scraper import tasks
from scraper.models import Frequency, Schedule, Source


@pytest.mark.django_db
def test_due_schedules_are_queued_once(monkeypatch):
    queued = []
    monkeypatch.setattr(tasks.run_source_task, "delay", lambda source_id: queued.append(source_id))
    due = Source.objects.create(name="Due", start_url="https://example.gov/")
    Schedule.objects.create(source=due, frequency=Frequency.DAILY)
    later = Source.objects.create(name="Later", start_url="https://example.gov/")
    Schedule.objects.create(
        source=later, frequency=Frequency.DAILY, next_run=timezone.now() + timedelta(days=1)
    )
    assert tasks.enqueue_due_schedules() == 1
    assert queued == [due.id]
    schedule = Schedule.objects.get(source=due)
    assert schedule.last_run is not None
    assert schedule.next_run > timezone.now()
    assert tasks.enqueue_due_schedules() == 0


@pytest.mark.django_db
def test_disabled_schedule_is_skipped(monkeypatch):
    queued = []
    monkeypatch.setattr(tasks.run_source_task, "delay", lambda source_id: queued.append(source_id))
    source = Source.objects.create(name="Off", start_url="https://example.gov/")
    Schedule.objects.create(source=source, frequency=Frequency.DAILY, is_enabled=False)
    assert tasks.enqueue_due_schedules() == 0
    assert queued == []
