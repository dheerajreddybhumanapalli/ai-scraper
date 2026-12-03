from django.contrib import admin

from scraper.models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("id", "source", "step", "status", "ingested", "created_at", "updated_at")
    list_filter = ("status", "source")
    search_fields = ("source__name", "error")
    readonly_fields = ("created_at", "updated_at", "result", "error", "output_dir")

    @admin.display(description="Ingested")
    def ingested(self, obj):
        return (obj.result or {}).get("ingested", "—")
