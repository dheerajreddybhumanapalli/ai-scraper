from django.contrib import admin
from django.db import models
from jsoneditor.forms import JSONEditor

from scraper.models import AIPrompt, Prompt, Source, Step

admin.site.register(AIPrompt)


class PromptInline(admin.TabularInline):
    model = Prompt
    extra = 0
    fields = ("order", "name", "purpose", "prompt", "ai_model", "is_active")


class StepInline(admin.TabularInline):
    model = Step
    extra = 0
    fields = ("order", "name", "step_type", "config", "is_active")
    show_change_link = True
    formfield_overrides = {models.JSONField: {"widget": JSONEditor}}


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "category", "download_type", "is_active", "periodic")
    list_filter = ("category", "download_type", "is_active")
    search_fields = ("name", "slug", "start_url")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [StepInline]
    actions = ["run_selected"]
    formfield_overrides = {models.JSONField: {"widget": JSONEditor}}

    @admin.action(description="Run selected sources")
    def run_selected(self, request, queryset):
        from django.contrib import messages

        from scraper.tasks import run_source_task

        for source in queryset:
            run_source_task.delay(source.id)
        self.message_user(request, f"Queued {queryset.count()} source(s).", messages.SUCCESS)


@admin.register(Step)
class StepAdmin(admin.ModelAdmin):
    list_display = ("source", "order", "name", "step_type", "is_active")
    list_filter = ("step_type", "is_active")
    inlines = [PromptInline]
    formfield_overrides = {models.JSONField: {"widget": JSONEditor}}
