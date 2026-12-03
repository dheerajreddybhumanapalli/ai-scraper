import pytest
from django.test import override_settings

from scraper.models import Job, JobStatus, Source, Step


class FakeResult:
    id = "task-1"

    def __str__(self):
        return self.id


@pytest.mark.django_db
@override_settings(SCRAPER_API_KEY="secret")
def test_run_requires_api_key(client, monkeypatch):
    from scraper import tasks

    monkeypatch.setattr(tasks.run_source_task, "delay", lambda source_id: FakeResult())
    source = Source.objects.create(name="API", start_url="https://example.gov/")
    Step.objects.create(source=source, name="run", order=1)
    response = client.post(f"/api/sources/{source.id}/run/")
    assert response.status_code == 401
    response = client.post(f"/api/sources/{source.id}/run/", HTTP_X_API_KEY="secret")
    assert response.status_code == 202
    assert response.json()["task_id"] == "task-1"


@pytest.mark.django_db
def test_job_list_and_detail(client):
    source = Source.objects.create(name="API2", start_url="https://example.gov/")
    step = Step.objects.create(source=source, name="run", order=1)
    job = Job.objects.create(source=source, step=step, status=JobStatus.COMPLETED)
    listing = client.get("/api/jobs/").json()
    assert listing["jobs"][0]["id"] == job.id
    detail = client.get(f"/api/jobs/{job.id}/").json()
    assert detail["status"] == "completed"


@pytest.mark.django_db
def test_job_list_filters_by_source_slug(client):
    first = Source.objects.create(name="One", start_url="https://example.gov/")
    second = Source.objects.create(name="Two", start_url="https://example.gov/")
    step_a = Step.objects.create(source=first, name="run", order=1)
    step_b = Step.objects.create(source=second, name="run", order=1)
    Job.objects.create(source=first, step=step_a, status=JobStatus.COMPLETED)
    Job.objects.create(source=second, step=step_b, status=JobStatus.FAILED)
    payload = client.get("/api/jobs/?source=one").json()
    assert len(payload["jobs"]) == 1
    assert payload["jobs"][0]["source"] == "one"


@pytest.mark.django_db
def test_demo_records_csv(client):
    response = client.get("/api/demo/records.csv")
    assert response.status_code == 200
    body = response.content.decode()
    assert body.splitlines()[0] == "id,name,amount,date"
    assert len(body.strip().splitlines()) == 4
