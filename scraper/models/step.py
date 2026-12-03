from django.db import models

from .base import TimeStampedModel


class StepType(models.TextChoices):
    FETCH = "fetch", "Fetch"
    EXTRACT = "extract", "Extract"
    TRANSFORM = "transform", "Transform"
    VALIDATE = "validate", "Validate"
    INGEST = "ingest", "Ingest"
    CUSTOM = "custom", "Custom"


class Step(TimeStampedModel):
    source = models.ForeignKey("scraper.Source", on_delete=models.CASCADE, related_name="steps")
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    step_type = models.CharField(max_length=16, choices=StepType.choices, default=StepType.CUSTOM)
    config = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["source", "order"]
        unique_together = [("source", "order")]

    def __str__(self):
        return f"{self.source_id}#{self.order} {self.name}"
