from django.contrib import admin
from django.db import models
from jsoneditor.forms import JSONEditor

from scraper.models import Transformation


@admin.register(Transformation)
class TransformationAdmin(admin.ModelAdmin):
    list_display = ("name", "updated_at")
    search_fields = ("name",)
    formfield_overrides = {models.JSONField: {"widget": JSONEditor}}
