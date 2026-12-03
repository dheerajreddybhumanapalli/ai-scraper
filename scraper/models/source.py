from django.db import models
from django.utils.text import slugify

from .base import TimeStampedModel


class SourceCategory(models.TextChoices):
    CAMPAIGN_FINANCE = "campaign_finance", "Campaign finance"
    COURTS = "courts", "Courts"
    BUSINESS_REGS = "business_regs", "Business registrations"
    LOBBYING = "lobbying", "Lobbying"
    LICENSES = "licenses", "Licenses"
    WATCHLISTS = "watchlists", "Watchlists and sanctions"
    PUBLIC_EMPLOYEES = "public_employees", "Public employees"
    DATA_BREACHES = "data_breaches", "Data breaches"
    INTELLECTUAL_PROPERTY = "intellectual_property", "Intellectual property"
    MISC = "misc", "Misc"


class DownloadType(models.TextChoices):
    HTML = "html", "HTML page"
    PDF = "pdf", "PDF document"
    EXCEL = "excel", "Excel workbook"
    CSV = "csv", "CSV file"
    JSON = "json", "JSON file"
    XPATH = "xpath", "XPath extraction"
    TIKA = "tika", "Apache Tika"


class Source(TimeStampedModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    category = models.CharField(
        max_length=32, choices=SourceCategory.choices, default=SourceCategory.MISC
    )
    start_url = models.URLField(max_length=2048)
    download_type = models.CharField(
        max_length=16, choices=DownloadType.choices, default=DownloadType.HTML
    )
    proxy_url = models.URLField(max_length=512, blank=True, default="")
    user_agent = models.CharField(max_length=512, blank=True, default="")
    config = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    ai_prompt = models.ForeignKey(
        "scraper.AIPrompt",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sources",
    )
    transformation = models.ForeignKey(
        "scraper.Transformation",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sources",
    )
    schema = models.ForeignKey(
        "scraper.SourceSchema",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sources",
    )

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:200] or "source"
            slug, counter = base, 1
            while Source.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def live_search(self):
        return bool(self.config.get("live_search", False))

    @property
    def periodic(self):
        return bool(self.config.get("periodic", False))

    @property
    def from_date(self):
        return self.config.get("from_date")

    @property
    def pipeline(self):
        return self.config.get("pipeline") or []

    @property
    def is_pipeline_mode(self):
        return bool(self.pipeline)
