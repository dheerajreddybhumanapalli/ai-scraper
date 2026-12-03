from django.db import models

from .base import TimeStampedModel


class PromptPurpose(models.TextChoices):
    INSTRUCTION = "instruction", "Instruction"
    EXTRACTION = "extraction", "Extraction"
    VALIDATION = "validation", "Validation"


class Prompt(TimeStampedModel):
    step = models.ForeignKey("scraper.Step", on_delete=models.CASCADE, related_name="prompts")
    name = models.CharField(max_length=255)
    prompt = models.TextField()
    purpose = models.CharField(
        max_length=16, choices=PromptPurpose.choices, default=PromptPurpose.INSTRUCTION
    )
    ai_model = models.CharField(max_length=128, blank=True, default="")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["step", "order"]
        unique_together = [("step", "order")]

    def __str__(self):
        return f"{self.step_id}#{self.order} {self.name}"
