from django.db import models

from .base import TimeStampedModel


class SchemaType(models.TextChoices):
    CAMPAIGN_FINANCE_CONTRIBUTION = "campaign_finance_contribution", "Campaign finance contribution"
    CAMPAIGN_FINANCE_EXPENDITURE = "campaign_finance_expenditure", "Campaign finance expenditure"
    BUSINESS_REGISTRATION = "business_registration", "Business registration"
    COURT_RECORD = "court_record", "Court record"
    LOBBYING = "lobbying", "Lobbying"
    LICENSE = "license", "License"
    WATCHLIST = "watchlist", "Watchlist"
    PUBLIC_EMPLOYEE = "public_employee", "Public employee"
    GENERIC = "generic", "Generic"


class SourceSchema(TimeStampedModel):
    """A named set of typed columns. A schema may extend another schema.

    Columns are stored as a list of dicts::

        [{"name": "contributor_name", "type": "string", "key": True},
         {"name": "amount", "type": "currency"},
         {"name": "contribution_date", "type": "date", "index": True}]
    """

    name = models.CharField(max_length=255, unique=True)
    schema_type = models.CharField(
        max_length=48, choices=SchemaType.choices, default=SchemaType.GENERIC
    )
    base = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="extensions"
    )
    columns = models.JSONField(default=list, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def _chain(self):
        node, seen = self, set()
        while node is not None and node.pk not in seen:
            seen.add(node.pk)
            yield node
            node = node.base

    def get_columns(self):
        """Deep-merge the base chain; child columns override by name, order kept."""
        merged, order = {}, []
        for schema in reversed(list(self._chain())):
            for column in schema.columns or []:
                name = column.get("name")
                if not name:
                    continue
                if name not in merged:
                    order.append(name)
                    merged[name] = dict(column)
                else:
                    merged[name].update(column)
        return [merged[name] for name in order]
