from django.db import models

from .base import TimeStampedModel


class JobStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    RUNNING = "running", "Running"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class Job(TimeStampedModel):
    source = models.ForeignKey("scraper.Source", on_delete=models.CASCADE, related_name="jobs")
    step = models.ForeignKey(
        "scraper.Step", null=True, blank=True, on_delete=models.CASCADE, related_name="jobs"
    )
    status = models.CharField(max_length=16, choices=JobStatus.choices, default=JobStatus.PENDING)
    output_dir = models.CharField(max_length=1024, blank=True, default="")
    error = models.TextField(blank=True, default="")
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = [("source", "step")]

    def __str__(self):
        return f"Job {self.pk} {self.source.slug} step={self.step_id} [{self.status}]"
