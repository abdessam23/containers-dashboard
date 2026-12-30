# Container Security Dashboard changelog

## 2026-12-30 — Gemini integration (`8fc058f`)

**Suggest fix** and **Regenerate** now use Google Gemini in place of Anthropic
Claude. When a user requests a suggestion, the [remediation service](web/src/scanner/services/remediation.py)
sends the image name, CVE ID, package name, and severity to Google. The dashboard
saves the returned text on the finding for review. Regenerating replaces the
previous suggestion on success. The dashboard does not apply the fix or change
the triage status.

### Upgrade an existing installation

Keep the existing database and Django settings in your local `.env`. Replace
the two Claude settings using the names in [.env.example](.env.example).

| Previous setting | Current setting | Value |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | `GEMINI_API_KEY` | A Google Gemini API key, or blank to leave suggestions unavailable |
| `ANTHROPIC_MODEL` | `GEMINI_MODEL` | Defaults to `gemini-3.5-flash` |

Run `make up` to rebuild and start the stack with the updated configuration.
No database migration is needed for this change. Scanning, report imports,
and triage work without a Gemini key.

Git now ignores `env` in addition to `.env`. Keep credentials in the local
file and leave the key blank in the committed example.

### Verification

Docker Compose configuration validation and all 11 Django scanner tests passed
during the migration. The [tests](web/src/scanner/tests.py) use a mocked Gemini
response to check the request, returned text, and empty results. They also
cover missing credentials. A live Gemini request was not verified.

### Existing image source limitation

The Gemini change left [Trivy's image source](web/src/scanner/services/trivy.py)
unchanged. The dashboard looks up images in remote registries. For example,
`dashboard-web` resolves to `docker.io/library/dashboard-web:latest` even if
Docker Compose built that image locally. An authorization error from that
registry is unrelated to the Gemini key.

The web container has no host Docker socket. The dashboard accepts existing
Trivy JSON reports, but it cannot import Docker image TAR archives.
