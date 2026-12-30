# Container Security Dashboard

A Django dashboard for storing Trivy image-scan history, triaging findings, and
generating optional AI-assisted remediation recommendations. Django runs under
Gunicorn in `web`; Nginx is the only published application service, and
PostgreSQL data is kept in the `postgres_data` named volume.

See the [changelog](CHANGELOG.md) for the Gemini migration and configuration changes.

## Services

The Docker Compose stack contains three services:

- `db`: PostgreSQL 17, exposed only inside the Docker network.
- `web`: Django application served by Gunicorn on port 8000, with Trivy installed
  for registry image scans.
- `nginx`: public reverse proxy on port 80.

The stack uses:

- `postgres_data`: persistent PostgreSQL data.
- `static_data`: collected Django static files shared with Nginx.
- `trivy_cache`: cached vulnerability database for Trivy.
- `dashnetwork`: private bridge network for communication between services.

On web-container startup, migrations are applied, static files are collected,
and Gunicorn starts automatically. The process is implemented in
`web/tools/scripts.sh`.

## Current setup behavior

The project setup has also been checked and corrected in the following ways:

- The Makefile uses valid Docker Compose commands and exposes its targets as
  non-file targets.
- `make up` builds and starts the stack.
- `.env` must use `KEY=value` syntax; PostgreSQL and Django settings are
  read from it.
- Docker Compose configuration is validated before containers are started.
- Database migrations run automatically in the `web` container.
- Django static files are collected into `static_data` for Nginx.
- The application is reachable on port 80 through Nginx.
- Staff users can start Trivy scans of registry-accessible images from the
  dashboard; the host Docker socket is not mounted into the web container.
- No Django account is created automatically; a supervisor must be created
  once with `createsuperuser`.

## Prerequisites

- Docker Engine
- Docker Compose v2 (`docker compose`)
- GNU Make
- Optional: Trivy on your host, only if you want to scan outside the dashboard
  or upload a report manually

Verify the Docker installation with:

```sh
docker compose version
docker --version
make --version
```

## Configure the environment

Create `.env` from the provided example:

```sh
cp .env.example .env
```

The file must use `KEY=value` syntax, one setting per line. Do not use `:` or
other separators. Example values:

```dotenv
POSTGRES_DB=container_security
POSTGRES_USER=container_security
POSTGRES_PASSWORD=replace-with-a-strong-password
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash
```

Environment variable details:

- `POSTGRES_DB`: PostgreSQL database name.
- `POSTGRES_USER`: PostgreSQL application user.
- `POSTGRES_PASSWORD`: PostgreSQL application password.
- `DJANGO_SECRET_KEY`: required Django signing key. Use a strong, unique value.
- `DJANGO_DEBUG`: Django debug mode; use `False` outside local development.
- `DJANGO_ALLOWED_HOSTS`: comma-separated host names.
- `GEMINI_API_KEY`: optional Gemini API key for AI recommendations.
- `GEMINI_MODEL`: model used when the Gemini key is configured.

Keep `.env` private and avoid committing credentials or API keys.

## Start the project

Build and start the complete stack:

```sh
make up
```

The equivalent Docker Compose command is:

```sh
docker compose up --build -d
```

Check that all services are running:

```sh
docker compose ps
```

Both PostgreSQL and the web stack should report a running or healthy state.
Open <http://localhost/>. The root URL redirects unauthenticated users to
`/accounts/login/`.

## Create an account

No login is created automatically. Create a Django supervisor account with:

```sh
docker compose exec web python manage.py createsuperuser
```

Enter a username and password when prompted. Then sign in at
<http://localhost/>. The Django administration site is at
<http://localhost/admin/>.

To list existing Django accounts:

```sh
docker compose exec web python manage.py shell -c \
  "from django.contrib.auth import get_user_model; u=get_user_model(); print(list(u.objects.values_list('username', 'is_superuser')))"
```

## Scan an image from the dashboard

Trivy is installed in the `web` image, so you do not need to install it on the
host to use the dashboard scanner. Sign in as a staff user, enter an image
reference such as `nginx:alpine` in the **Scan a container image** form, then
select **Run Trivy scan**. The report is saved and its vulnerability findings
appear in the dashboard.

The scanner accesses images from registries using Trivy's remote image source.
The image must be available to the web container, and private registries must
be configured with credentials accessible to that container. Images that exist
only in the host's local Docker daemon are not scanned: the Docker socket is
intentionally not mounted into the web container. Scans may take several
minutes, depending on image size and registry speed.

To scan an image manually on the host instead, install Trivy locally, create a
JSON report, and submit it to the existing authenticated ingest endpoint as
described below.

## Make targets

The Makefile provides shortcuts for common Docker Compose operations:

| Command | Action |
| --- | --- |
| `make up` / `make all` | Build and start the complete stack in the background |
| `make down` | Stop and remove containers and volumes |
| `make stop` | Stop containers without removing them |
| `make start` | Start previously stopped containers |
| `make clean` | Stop containers, then remove containers and volumes |
| `make fclean` | Run `clean`, remove Compose images, volumes, and orphan containers |
| `make re` | Perform `fclean`, then start the stack again |

View the commands without executing them:

```sh
make -n up
make -n clean
make -n fclean
make -n re
```

Warning: `make down`, `make clean`, `make fclean`, and `make re` can remove
PostgreSQL data. Back up the `postgres_data` volume before using them if the
database must be retained.

## Verify and inspect the application

Check the public login page:

```sh
curl --head http://localhost/accounts/login/
```

It should return `HTTP/1.1 200 OK`. The `/` path should redirect to the login
page for unauthenticated requests.

Show service logs:

```sh
docker compose logs --tail=50
docker compose logs --tail=50 web
docker compose logs --tail=50 db
docker compose logs --tail=50 nginx
```

Follow live logs:

```sh
docker compose logs -f web
```

Open a shell in the web container:

```sh
docker compose exec web sh
```

Open PostgreSQL through the database container:

```sh
docker compose exec db psql -U container_security -d container_security
```

Replace the database credentials if your `.env` values differ.

## Manual Django setup

For a local setup outside Docker, run the following from `web/src` with a Python
environment configured and database variables available:

```sh
python manage.py makemigrations scanner
python manage.py migrate
python manage.py createsuperuser
```

## Ingest a Trivy JSON report

The authenticated `POST /reports/ingest/` endpoint accepts a raw JSON request
body or a multipart file field named `report`. Trivy's `ArtifactName` (or
`Metadata.RepoTags`) identifies the target image. A multipart `image` field
can override that name. The endpoint stores structured vulnerability data and
does not retain the submitted JSON.

Example scan and upload:

```sh
trivy image --format json --output trivy-report.json nginx:alpine
```

The endpoint requires a logged-in supervisor session and Django CSRF
protection. Sign in through the browser before posting from an HTTP client.
Include the authenticated session cookie and CSRF token when posting with
`curl`.
Malformed JSON and invalid report structures return a JSON error with HTTP 400.

Minimal sample payload:

```json
{
  "ArtifactName": "nginx:alpine",
  "Results": [
    {
      "Target": "nginx:alpine (alpine 3.20.3)",
      "Type": "alpine",
      "Vulnerabilities": [
        {
          "VulnerabilityID": "CVE-2025-1234",
          "PkgName": "openssl",
          "Severity": "HIGH",
          "InstalledVersion": "3.3.2-r0",
          "FixedVersion": "3.3.2-r1"
        }
      ]
    }
  ]
}
```

## Test

Run the focused Django workflow tests with:

```sh
cd web/src
DJANGO_SECRET_KEY=local-test-secret python manage.py test scanner
```
