import json
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import ScanReport, TargetImage, Vulnerability
from .services.remediation import RemediationError, generate_remediation
from .services.trivy import TrivyScanError, run_trivy_scan


class ScannerWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="supervisor",
            password="test-password",
        )
        self.client.force_login(self.user)

    def test_ingestion_stores_structured_report(self):
        response = self.client.post(
            reverse("scanner:ingest_report"),
            data=json.dumps(
                {
                    "ArtifactName": "nginx:alpine",
                    "Results": [
                        {
                            "Vulnerabilities": [
                                {
                                    "VulnerabilityID": "CVE-2025-1234",
                                    "PkgName": "openssl",
                                    "Severity": "critical",
                                    "FixedVersion": "3.1.1",
                                }
                            ]
                        }
                    ],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TargetImage.objects.count(), 1)
        report = ScanReport.objects.get()
        self.assertEqual(report.total_vulnerabilities, 1)
        finding = Vulnerability.objects.get()
        self.assertEqual(finding.cve_id, "CVE-2025-1234")
        self.assertEqual(finding.severity, Vulnerability.Severity.CRITICAL)
        self.assertEqual(finding.triage_status, Vulnerability.TriageStatus.OPEN)
        self.assertIsNone(finding.fix_code)

    def test_invalid_json_does_not_create_report(self):
        response = self.client.post(
            reverse("scanner:ingest_report"),
            data="{",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())
        self.assertEqual(ScanReport.objects.count(), 0)

    def test_uploaded_report_uses_image_override(self):
        uploaded_report = SimpleUploadedFile(
            "trivy.json",
            b'{"Results": [{"Vulnerabilities": []}]}',
            content_type="application/json",
        )
        response = self.client.post(
            reverse("scanner:ingest_report"),
            data={"image": "custom/nginx:latest", "report": uploaded_report},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TargetImage.objects.get().name, "custom/nginx:latest")
        self.assertEqual(ScanReport.objects.get().total_vulnerabilities, 0)

    @patch(
        "scanner.views.run_trivy_scan",
        return_value={
            "ArtifactName": "nginx:alpine",
            "Results": [
                {
                    "Vulnerabilities": [
                        {
                            "VulnerabilityID": "CVE-2025-1234",
                            "PkgName": "openssl",
                            "Severity": "HIGH",
                        }
                    ]
                }
            ],
        },
    )
    def test_staff_can_scan_and_store_image_report(self, run_scan):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])

        response = self.client.post(
            reverse("scanner:scan_image"),
            data={"image": "nginx:alpine"},
        )

        self.assertRedirects(response, reverse("scanner:dashboard"))
        run_scan.assert_called_once_with("nginx:alpine")
        report = ScanReport.objects.get()
        self.assertEqual(report.target_image.name, "nginx:alpine")
        self.assertEqual(report.total_vulnerabilities, 1)
        self.assertEqual(Vulnerability.objects.get().cve_id, "CVE-2025-1234")

    @patch("scanner.views.run_trivy_scan")
    def test_non_staff_cannot_start_image_scan(self, run_scan):
        response = self.client.post(
            reverse("scanner:scan_image"),
            data={"image": "nginx:alpine"},
        )

        self.assertEqual(response.status_code, 403)
        run_scan.assert_not_called()
        self.assertEqual(ScanReport.objects.count(), 0)

    @patch(
        "scanner.views.run_trivy_scan",
        side_effect=TrivyScanError("The Trivy scan timed out."),
    )
    def test_scan_failure_is_reported_without_creating_report(self, run_scan):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])

        response = self.client.post(
            reverse("scanner:scan_image"),
            data={"image": "nginx:alpine"},
            follow=True,
        )

        self.assertContains(response, "The Trivy scan timed out.")
        self.assertEqual(ScanReport.objects.count(), 0)
        run_scan.assert_called_once_with("nginx:alpine")

    def test_remediation_is_persisted(self):
        target = TargetImage.objects.create(name="nginx:alpine")
        report = ScanReport.objects.create(target_image=target)
        vulnerability = Vulnerability.objects.create(
            scan_report=report,
            cve_id="CVE-2025-1234",
            package_name="openssl",
            severity=Vulnerability.Severity.HIGH,
        )

        with patch("scanner.views.generate_remediation", return_value="Upgrade openssl."):
            response = self.client.post(
                reverse(
                    "scanner:remediate_vulnerability",
                    args=[vulnerability.pk],
                )
            )

        self.assertRedirects(response, reverse("scanner:dashboard"))
        vulnerability.refresh_from_db()
        self.assertEqual(vulnerability.fix_code, "Upgrade openssl.")

    def test_triage_status_can_be_updated(self):
        target = TargetImage.objects.create(name="nginx:alpine")
        report = ScanReport.objects.create(target_image=target)
        vulnerability = Vulnerability.objects.create(
            scan_report=report,
            cve_id="CVE-2025-1234",
            package_name="openssl",
            severity=Vulnerability.Severity.HIGH,
        )

        response = self.client.post(
            reverse("scanner:update_triage_status", args=[vulnerability.pk]),
            data={"triage_status": Vulnerability.TriageStatus.IN_PROGRESS},
        )

        self.assertRedirects(response, reverse("scanner:dashboard"))
        vulnerability.refresh_from_db()
        self.assertEqual(
            vulnerability.triage_status, Vulnerability.TriageStatus.IN_PROGRESS
        )

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"})
    @patch("scanner.services.remediation.urlopen")
    def test_gemini_recommendation(self, urlopen):
        report = ScanReport(target_image=TargetImage(name="example"))
        finding = Vulnerability(scan_report=report, cve_id="CVE-2025-1234")
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b'{"candidates":[{"content":{"parts":[{"text":"Upgrade"}]}}]}'
        self.assertEqual(generate_remediation(finding), "Upgrade")
        request = urlopen.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/test-model:generateContent"))
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        self.assertIn(finding.cve_id, json.loads(request.data)["contents"][0]["parts"][0]["text"])
        response.read.return_value = b'{"candidates":[]}'
        with self.assertRaises(RemediationError):
            generate_remediation(finding)

    def test_missing_api_key_fails_with_clear_error(self):
        target = TargetImage.objects.create(name="nginx:alpine")
        report = ScanReport.objects.create(target_image=target)
        vulnerability = Vulnerability(
            scan_report=report,
            cve_id="CVE-2025-1234",
            package_name="openssl",
            severity=Vulnerability.Severity.HIGH,
        )

        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            with self.assertRaisesRegex(RemediationError, "GEMINI_API_KEY"):
                generate_remediation(vulnerability)

    @patch("scanner.services.trivy.subprocess.run")
    def test_invalid_image_reference_is_rejected_without_running_trivy(self, run):
        with self.assertRaisesRegex(TrivyScanError, "valid container image"):
            run_trivy_scan("--help")
        run.assert_not_called()
