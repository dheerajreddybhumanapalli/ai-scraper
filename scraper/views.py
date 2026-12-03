import csv
import io

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from scraper.models import Job, Source


def health(request):
    return JsonResponse({"status": "ok"})


def demo_records(request):
    """Small deterministic CSV used by the demo sources and end-to-end tests."""
    rows = [
        {"id": "1", "name": "Alpha Holdings", "amount": "$1,000.00", "date": "2024-01-15"},
        {"id": "2", "name": "Beta LLC", "amount": "($250.50)", "date": "2024-02-20"},
        {"id": "3", "name": "Gamma Inc", "amount": "$75", "date": "2024-03-01"},
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["id", "name", "amount", "date"])
    writer.writeheader()
    writer.writerows(rows)
    return HttpResponse(buffer.getvalue(), content_type="text/csv")


def _authorized(request):
    expected = settings.SCRAPER_API_KEY
    if not expected:
        return True
    return request.headers.get("X-API-Key") == expected


@csrf_exempt
@require_http_methods(["POST"])
def run_source(request, pk):
    if not _authorized(request):
        return JsonResponse({"error": "unauthorized"}, status=401)
    source = get_object_or_404(Source, pk=pk)
    from scraper.tasks import run_source_task

    result = run_source_task.delay(source.id)
    return JsonResponse({"source": source.slug, "task_id": str(result)}, status=202)


@require_http_methods(["GET"])
def job_list(request):
    if not _authorized(request):
        return JsonResponse({"error": "unauthorized"}, status=401)
    jobs = Job.objects.select_related("source", "step")
    slug = request.GET.get("source")
    if slug:
        jobs = jobs.filter(source__slug=slug)
    return JsonResponse(
        {
            "jobs": [
                {
                    "id": job.id,
                    "source": job.source.slug,
                    "step": job.step.name if job.step else None,
                    "status": job.status,
                    "error": job.error,
                    "result": job.result,
                }
                for job in jobs[:200]
            ]
        }
    )


@require_http_methods(["GET"])
def job_detail(request, pk):
    if not _authorized(request):
        return JsonResponse({"error": "unauthorized"}, status=401)
    job = get_object_or_404(Job.objects.select_related("source", "step"), pk=pk)
    return JsonResponse(
        {
            "id": job.id,
            "source": job.source.slug,
            "step": job.step.name if job.step else None,
            "status": job.status,
            "error": job.error,
            "result": job.result,
        }
    )
