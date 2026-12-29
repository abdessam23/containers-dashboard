from django.urls import path

from . import views

app_name = "scanner"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("reports/ingest/", views.ingest_report, name="ingest_report"),
    path("scan/", views.scan_image, name="scan_image"),
    path(
        "vulnerabilities/<int:vulnerability_id>/remediate/",
        views.remediate_vulnerability,
        name="remediate_vulnerability",
    ),
    path(
        "vulnerabilities/<int:vulnerability_id>/triage/",
        views.update_triage_status,
        name="update_triage_status",
    ),
]
