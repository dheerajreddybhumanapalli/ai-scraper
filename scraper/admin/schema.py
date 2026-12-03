from django.contrib import admin
from django.db import models
from jsoneditor.forms import JSONEditor

from scraper.models import SourceSchema


@admin.register(SourceSchema)
class SourceSchemaAdmin(admin.ModelAdmin):
    list_display = ("name", "schema_type", "base", "version", "updated_at")
    list_filter = ("schema_type",)
    search_fields = ("name",)
    formfield_overrides = {models.JSONField: {"widget": JSONEditor}}
