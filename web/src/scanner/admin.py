from django.contrib import admin

from .models import ScanReport, TargetImage, Vulnerability


@admin.register(TargetImage)
class TargetImageAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(ScanReport)
class ScanReportAdmin(admin.ModelAdmin):
    list_display = ("target_image", "scanned_at", "total_vulnerabilities")
    list_filter = ("scanned_at",)
    search_fields = ("target_image__name",)


@admin.register(Vulnerability)
class VulnerabilityAdmin(admin.ModelAdmin):
    list_display = (
        "cve_id",
        "package_name",
        "severity",
        "triage_status",
        "scan_report",
    )
    list_filter = ("severity", "triage_status")
    search_fields = ("cve_id", "package_name", "scan_report__target_image__name")
