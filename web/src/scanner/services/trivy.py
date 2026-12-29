import json
import re
import subprocess
import tempfile
from pathlib import Path


_IMAGE_REFERENCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,254}\Z")
_MAX_REPORT_SIZE = 25 * 1024 * 1024
_SCAN_TIMEOUT_SECONDS = 330


class TrivyScanError(Exception):
    pass


def run_trivy_scan(image_reference):
    if not isinstance(image_reference, str) or not _IMAGE_REFERENCE.fullmatch(
        image_reference
    ):
        raise TrivyScanError("Enter a valid container image reference.")

    with tempfile.TemporaryDirectory(prefix="trivy-scan-") as temp_dir:
        report_path = Path(temp_dir) / "report.json"
        command = [
            "trivy",
            "image",
            "--image-src",
            "remote",
            "--scanners",
            "vuln",
            "--format",
            "json",
            "--quiet",
            "--timeout",
            "5m",
            "--output",
            str(report_path),
            image_reference,
        ]
        try:
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=_SCAN_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as exc:
            raise TrivyScanError(
                "Trivy is unavailable in the web container. Rebuild the web image."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise TrivyScanError("The Trivy scan timed out.") from exc

        if result.returncode:
            error_detail = (result.stderr or "Unknown Trivy error").strip()
            raise TrivyScanError(f"Trivy could not scan this image: {error_detail[:500]}")

        if not report_path.is_file() or report_path.stat().st_size > _MAX_REPORT_SIZE:
            raise TrivyScanError("Trivy did not produce a valid report within the size limit.")

        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TrivyScanError("Trivy produced invalid JSON.") from exc

    if not isinstance(report, dict):
        raise TrivyScanError("Trivy produced an invalid report.")
    return report
