import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import ScanReport, TargetImage, Vulnerability
from .services.remediation import RemediationError, generate_remediation
from .services.trivy import TrivyScanError, run_trivy_scan


class InvalidTrivyReport(ValueError):
    pass


def _read_report(request):
    uploaded_file = request.FILES.get("report")
    if uploaded_file:
        try:
            return json.loads(uploaded_file.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InvalidTrivyReport("The uploaded file is not valid UTF-8 JSON.") from exc

    try:
        return json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InvalidTrivyReport("The request body is not valid UTF-8 JSON.") from exc


def _parse_trivy_report(data, image_override=""):
    if not isinstance(data, dict):
        raise InvalidTrivyReport("The JSON report must be an object.")

    metadata = data.get("Metadata") or {}
    if not isinstance(metadata, dict):
        raise InvalidTrivyReport("The report Metadata field must be an object.")

    image_name = image_override or data.get("ArtifactName")
    if not image_name:
        repo_tags = metadata.get("RepoTags") or []
        if isinstance(repo_tags, list):
            image_name = next((tag for tag in repo_tags if isinstance(tag, str) and tag), "")
    if not isinstance(image_name, str) or not image_name.strip():
        raise InvalidTrivyReport(
            "The report must include ArtifactName or Metadata.RepoTags, "
            "or provide an image form field."
        )
    if len(image_name.strip()) > 255:
        raise InvalidTrivyReport("The target image name must be 255 characters or fewer.")

    results = data.get("Results")
    if not isinstance(results, list):
        raise InvalidTrivyReport("The report Results field must be an array.")

    parsed_vulnerabilities = []
    for result in results:
        if not isinstance(result, dict):
            raise InvalidTrivyReport("Each Results entry must be an object.")
        findings = result.get("Vulnerabilities") or []
        if not isinstance(findings, list):
            raise InvalidTrivyReport("Each Vulnerabilities field must be an array.")
        for finding in findings:
            if not isinstance(finding, dict):
                raise InvalidTrivyReport("Each vulnerability entry must be an object.")
            cve_id = finding.get("VulnerabilityID")
            if not isinstance(cve_id, str) or not cve_id.strip():
                raise InvalidTrivyReport(
                    "Each vulnerability entry must include a VulnerabilityID."
                )
            if len(cve_id.strip()) > 100:
                raise InvalidTrivyReport("VulnerabilityID must be 100 characters or fewer.")
            package_name = finding.get("PkgName") or ""
            if not isinstance(package_name, str):
                raise InvalidTrivyReport("PkgName must be a string.")
            if len(package_name) > 255:
                raise InvalidTrivyReport("PkgName must be 255 characters or fewer.")
            severity = str(finding.get("Severity") or "UNKNOWN").upper()
            if severity not in Vulnerability.Severity.values:
                severity = Vulnerability.Severity.UNKNOWN
            parsed_vulnerabilities.append(
                {
                    "cve_id": cve_id.strip(),
                    "package_name": package_name,
                    "severity": severity,
                }
            )

    return image_name.strip(), parsed_vulnerabilities


@login_required
def dashboard(request):
    vulnerabilities = Vulnerability.objects.select_related(
        "scan_report__target_image"
    ).order_by("-scan_report__scanned_at", "cve_id")

    query = request.GET.get("q", "").strip()
    severity = request.GET.get("severity", "").upper()
    triage_status = request.GET.get("status", "").upper()
    if query:
        vulnerabilities = vulnerabilities.filter(
            Q(cve_id__icontains=query)
            | Q(package_name__icontains=query)
            | Q(scan_report__target_image__name__icontains=query)
        )
    if severity in Vulnerability.Severity.values:
        vulnerabilities = vulnerabilities.filter(severity=severity)
    if triage_status in Vulnerability.TriageStatus.values:
        vulnerabilities = vulnerabilities.filter(triage_status=triage_status)

    page = Paginator(vulnerabilities, 25).get_page(request.GET.get("page"))
    context = {
        "total_images": TargetImage.objects.count(),
        "total_reports": ScanReport.objects.count(),
        "critical_high_count": Vulnerability.objects.filter(
            severity__in=[
                Vulnerability.Severity.CRITICAL,
                Vulnerability.Severity.HIGH,
            ]
        ).count(),
        "latest_reports": ScanReport.objects.select_related("target_image")
        .annotate(vulnerability_count=Count("vulnerability"))
        .order_by("-scanned_at")[:5],
        "vulnerabilities": page,
        "page": page,
        "query": query,
        "selected_severity": severity,
        "selected_status": triage_status,
        "severities": Vulnerability.Severity.choices,
        "triage_statuses": Vulnerability.TriageStatus.choices,
        "can_scan_images": request.user.is_staff,
    }
    return render(request, "scanner/dashboard.html", context)


@login_required
@require_POST
def ingest_report(request):
    try:
        data = _read_report(request)
        image_name, findings = _parse_trivy_report(
            data, request.POST.get("image", "").strip()
        )
    except InvalidTrivyReport as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    with transaction.atomic():
        target_image, _ = TargetImage.objects.get_or_create(name=image_name)
        scan_report = ScanReport.objects.create(
            target_image=target_image,
            total_vulnerabilities=len(findings),
        )
        Vulnerability.objects.bulk_create(
            [
                Vulnerability(scan_report=scan_report, **finding)
                for finding in findings
            ]
        )

    return JsonResponse(
        {
            "scan_report_id": scan_report.pk,
            "target_image": target_image.name,
            "total_vulnerabilities": scan_report.total_vulnerabilities,
        },
        status=201,
    )


@login_required
@require_POST
def scan_image(request):
    if not request.user.is_staff:
        raise PermissionDenied

    image_reference = request.POST.get("image", "").strip()
    try:
        report = run_trivy_scan(image_reference)
        image_name, findings = _parse_trivy_report(report, image_reference)
    except (TrivyScanError, InvalidTrivyReport) as exc:
        messages.error(request, str(exc))
        return redirect("scanner:dashboard")

    with transaction.atomic():
        target_image, _ = TargetImage.objects.get_or_create(name=image_name)
        scan_report = ScanReport.objects.create(
            target_image=target_image,
            total_vulnerabilities=len(findings),
        )
        Vulnerability.objects.bulk_create(
            [
                Vulnerability(scan_report=scan_report, **finding)
                for finding in findings
            ]
        )

    messages.success(
        request,
        f"Scanned {target_image.name}: "
        f"{scan_report.total_vulnerabilities} vulnerabilities found.",
    )
    return redirect("scanner:dashboard")


@login_required
@require_POST
def remediate_vulnerability(request, vulnerability_id):
    vulnerability = get_object_or_404(
        Vulnerability.objects.select_related(
            "scan_report__target_image"
        ),
        pk=vulnerability_id,
    )
    try:
        vulnerability.fix_code = generate_remediation(vulnerability)
    except RemediationError as exc:
        messages.error(request, str(exc))
    else:
        vulnerability.save(update_fields=["fix_code"])
        messages.success(request, f"Remediation saved for {vulnerability.cve_id}.")
    return redirect("scanner:dashboard")


@login_required
@require_POST
def update_triage_status(request, vulnerability_id):
    vulnerability = get_object_or_404(Vulnerability, pk=vulnerability_id)
    status = request.POST.get("triage_status", "")
    if status not in Vulnerability.TriageStatus.values:
        messages.error(request, "Select a valid triage status.")
    else:
        vulnerability.triage_status = status
        vulnerability.save(update_fields=["triage_status"])
        messages.success(request, f"{vulnerability.cve_id} triage status updated.")
    return redirect("scanner:dashboard")
