from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health),
    path("demo/records.csv", views.demo_records),
    path("sources/<int:pk>/run/", views.run_source),
    path("jobs/", views.job_list),
    path("jobs/<int:pk>/", views.job_detail),
]
