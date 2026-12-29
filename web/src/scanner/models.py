from django.db import models


class TargetImage(models.Model):
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ScanReport(models.Model):
    target_image = models.ForeignKey(TargetImage, on_delete=models.CASCADE)
    scanned_at = models.DateTimeField(auto_now_add=True)
    total_vulnerabilities = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.target_image.name} scanned at {self.scanned_at:%Y-%m-%d %H:%M}"


class Vulnerability(models.Model):
    class Severity(models.TextChoices):
        CRITICAL = "CRITICAL", "Critical"
        HIGH = "HIGH", "High"
        MEDIUM = "MEDIUM", "Medium"
        LOW = "LOW", "Low"
        UNKNOWN = "UNKNOWN", "Unknown"

    class TriageStatus(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        RESOLVED = "RESOLVED", "Resolved"

    scan_report = models.ForeignKey(ScanReport, on_delete=models.CASCADE)
    cve_id = models.CharField(max_length=100, db_index=True)
    package_name = models.CharField(max_length=255, blank=True)
    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        default=Severity.UNKNOWN,
        db_index=True,
    )
    triage_status = models.CharField(
        max_length=20,
        choices=TriageStatus.choices,
        default=TriageStatus.OPEN,
        db_index=True,
    )
    fix_code = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.cve_id} in {self.package_name or 'unknown package'}"
