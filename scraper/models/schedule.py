from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.db import models
from django.utils import timezone

from .base import TimeStampedModel


class Frequency(models.TextChoices):
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"
    MONTHLY = "monthly", "Monthly"


class Schedule(TimeStampedModel):
    source = models.OneToOneField(
        "scraper.Source", on_delete=models.CASCADE, related_name="schedule"
    )
    frequency = models.CharField(max_length=16, choices=Frequency.choices, default=Frequency.DAILY)
    from_date = models.DateField(null=True, blank=True)
    next_run = models.DateTimeField(null=True, blank=True)
    last_run = models.DateTimeField(null=True, blank=True)
    is_enabled = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.source.slug} every {self.frequency}"

    def compute_next(self, now=None):
        now = now or timezone.now()
        anchor = self.next_run or now
        if self.frequency == Frequency.DAILY:
            return anchor + timedelta(days=1)
        if self.frequency == Frequency.WEEKLY:
            return anchor + timedelta(weeks=1)
        return anchor + relativedelta(months=1)

    def is_due(self, now=None):
        if not self.is_enabled:
            return False
        now = now or timezone.now()
        return self.next_run is None or self.next_run <= now
