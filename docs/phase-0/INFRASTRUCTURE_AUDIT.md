# Phase 0 — Infrastructure Audit

**Date:** 2026-03-12

## 1. Docker Compose (production: `docker-compose.yml`)

### Original issues found and fixed

| ID | Issue | Fix applied in Phase 0 |
|---|---|---|
| INF-01 | `db` service published `5432:5432` on all host interfaces | Port mapping removed; db reachable only on internal bridge network |
| INF-02 | `backend` service published `8000:8000` on all interfaces | Bound to `127.0.0.1:8000:8000` |
| INF-03 | No explicit compose file version pin / platform pin | LOW — left as is (image tags are pinned to major versions) |

### Verified good

- `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` are mandatory (`:?` error syntax).
- Named volumes `tenderforge_postgres_data`, `tenderforge_storage_data` for persistence.
- Healthchecks on all three services (pg_isready, curl /health, wget /).
- `depends_on` with `condition: service_healthy` for backend → db and frontend → backend.
- Frontend (nginx) is the only service published on an external interface (`80:80`), which is the intended ingress.
- Nginx proxies `/api/` to `backend:8000` and enforces a 50 MB body limit matching `MAX_UPLOAD_SIZE_BYTES`.

## 2. Backend Dockerfile

Multi-stage `python:3.12-slim`. Non-root user (UID 1001). Dependencies installed to user site-packages in the builder and copied over. Healthcheck via curl. Four uvicorn workers. Storage directories pre-created with correct ownership.

| ID | Issue | Severity |
|---|---|---|
| INF-04 | `frontend/dist` must be built on the host before the backend image build (context copies it in) | MEDIUM — build ordering dependency; a multi-service CI build step is needed (Phase 2) |
| INF-05 | No `--require-hashes` / lock-based pip install | MEDIUM — Phase 2 dependency locking |

## 3. Development compose (`docker-compose.dev.yml`)

Present; appropriate for local development (bind mounts, dev servers). Lower priority for this audit; to be validated in Phase 2.

## 4. Local development environment

- `.env.example` documents all environment variables (now corrected for CORS and JWT).
- `config/application.yaml` and 8 sibling YAML files hold business policies centrally.
- No `.env` file is committed (verified: `.gitignore` covers it, and none exists on disk).

## 5. Missing infrastructure

| ID | Gap | Phase |
|---|---|---|
| INF-06 | No CI pipeline (no `.github/workflows/`) | 2 |
| INF-07 | No staging environment definition | 2 |
| INF-08 | No secret manager integration (env vars only) | 3+ |
| INF-09 | Docker build not verified in Phase 0 (Docker Desktop availability) | 2 |
| INF-10 | No observability stack (metrics/scrape endpoint) | 2 |
