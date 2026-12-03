from datetime import timedelta

import pytest
from django.db import IntegrityError
from django.utils import timezone

from scraper.models import (
    Frequency,
    Job,
    JobStatus,
    Prompt,
    Schedule,
    Source,
    SourceCategory,
    SourceSchema,
    Step,
    Transformation,
)


@pytest.mark.django_db
def test_source_slug_is_generated_and_unique():
    a = Source.objects.create(name="Florida Campaign Finance", start_url="https://example.gov/a")
    b = Source.objects.create(name="Florida Campaign Finance", start_url="https://example.gov/b")
    assert a.slug == "florida-campaign-finance"
    assert b.slug == "florida-campaign-finance-2"


@pytest.mark.django_db
def test_source_defaults():
    source = Source.objects.create(name="Demo", start_url="https://example.gov/")
    assert source.category == SourceCategory.MISC
    assert source.is_active is True
    assert source.config == {}
    assert source.live_search is False
    assert source.periodic is False


@pytest.mark.django_db
def test_step_order_is_unique_per_source():
    source = Source.objects.create(name="S", start_url="https://example.gov/")
    Step.objects.create(source=source, name="one", order=1)
    with pytest.raises(IntegrityError):
        Step.objects.create(source=source, name="two", order=1)


@pytest.mark.django_db
def test_prompts_are_ordered_and_cascade():
    source = Source.objects.create(name="S2", start_url="https://example.gov/")
    step = Step.objects.create(source=source, name="one", order=1)
    Prompt.objects.create(step=step, name="b", prompt="B", order=2)
    Prompt.objects.create(step=step, name="a", prompt="A", order=1)
    assert [p.name for p in step.prompts.all()] == ["a", "b"]
    step.delete()
    assert Prompt.objects.count() == 0


@pytest.mark.django_db
def test_one_job_per_source_step():
    source = Source.objects.create(name="J", start_url="https://example.gov/")
    step = Step.objects.create(source=source, name="one", order=1)
    first = Job.objects.create(source=source, step=step)
    assert first.status == JobStatus.PENDING
    with pytest.raises(IntegrityError):
        Job.objects.create(source=source, step=step)


@pytest.mark.django_db
def test_transformation_operations_default_to_empty_list():
    transformation = Transformation.objects.create(name="noop")
    assert transformation.operations == []


@pytest.mark.django_db
def test_schema_inheritance_deep_merges_columns():
    base = SourceSchema.objects.create(
        name="base",
        columns=[
            {"name": "id", "type": "string", "key": True},
            {"name": "amount", "type": "currency"},
        ],
    )
    child = SourceSchema.objects.create(
        name="child",
        base=base,
        columns=[
            {"name": "amount", "type": "number", "doc": "override"},
            {"name": "date", "type": "date"},
        ],
    )
    columns = child.get_columns()
    assert [c["name"] for c in columns] == ["id", "amount", "date"]
    assert columns[1]["type"] == "number"
    assert columns[1]["doc"] == "override"
    assert columns[0]["key"] is True


@pytest.mark.django_db
def test_schedule_due_and_next_run():
    source = Source.objects.create(name="P", start_url="https://example.gov/")
    schedule = Schedule.objects.create(source=source, frequency=Frequency.DAILY)
    assert schedule.is_due() is True
    schedule.next_run = timezone.now() + timedelta(hours=1)
    assert schedule.is_due() is False
    assert schedule.compute_next() > schedule.next_run
