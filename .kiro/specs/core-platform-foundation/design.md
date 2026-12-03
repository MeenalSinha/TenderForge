# Core Platform Foundation — Design

## 1. Context
Builds on the Phase 0 audit. The existing FastAPI + React + SQLAlchemy architecture is preserved; this design adds tooling, CI, and platform hardening around it.

## 2. Component design

### 2.1 Dependency management
- Keep `backend/requirements.txt` as the runtime manifest (pinned floors).
- Add `backend/requirements-dev.txt` for pytest, pytest-asyncio, pytest-cov, ruff.
- Python lock: generate `requirements.lock` via `pip freeze` from a clean venv in CI; commit it for reproducibility. (No pip-tools/hash-pinning toolchain added without a documented need — YAGNI.)
- Frontend: keep `package-lock.json`; `npm ci` is the canonical install.

### 2.2 Backend tooling
- `ruff` as linter+formatter (`pyproject.toml` `[tool.ruff]`, line-length 100, target py311).
- Type checking: pyright config exists; CI installs pyright and runs it (non-blocking on stubs, blocking on real errors).
- Test runner unchanged: `pytest` with `pytest.ini`.

### 2.3 Frontend tooling
- ESLint 8 + `@typescript-eslint` + `eslint-plugin-react-hooks`.
- Vitest for unit tests (API client, formatters, shared utilities first).
- Scripts: `lint`, `test`, `format` added to `package.json`.

### 2.4 CI (`.github/workflows/ci.yml`)
Jobs:
1. `backend`: setup-python 3.12, install, `ruff check`, `pytest`, migration check (`alembic upgrade head` on a throwaway SQLite file).
2. `frontend`: setup-node 22, `npm ci`, `npm run lint`, `npm run test`, `npm run build`.
3. `secrets`: gitleaks-style secret scan (action: gitleaks/gitleaks-action or equivalent).
No deploy job. Production deploy requires a separately approved workflow (out of scope).

### 2.5 Configuration hardening
- Move `pool_recycle` from `session.py` into `Settings` (`DB_POOL_RECYCLE`, default 1800).
- Configuration provenance: `settings.masked_dict()` extended for any new secret; `/health/ready` reports dependency health, not configuration values.
- Consolidation check: grep-based guard in CI for duplicated literals of key settings (light-weight, documented).

### 2.6 Observability
- Extend `health.py` `/health/ready` to ping the database (`SELECT 1`) and check storage root writability.
- Structured logging already emits JSON with correlation IDs; add `X-Correlation-ID` to the health responses.
- No metrics endpoint in this phase (documented decision; a `/metrics` Prometheus surface is a later-phase addition with its own security review).

### 2.7 Background-processing foundation
- Decision: no Redis. Introduce a minimal DB-backed job queue using the existing `ProcessingJob` table plus a worker loop (`backend/app/services/job_runner.py`) invoked via a `python -m backend.app.worker` entry point.
- Job record: status (queued/running/succeeded/failed), attempts, max attempts, last error, timestamps, workspace/org scope.
- Retry policy: exponential backoff, max 3 attempts (from `monitoring_policies.yaml`).
- Document processing moves from synchronous route execution to job enqueue; routes return the job ID and the frontend polls `/documents/{id}/status` (endpoint already exists).

## 3. Error handling
- Job failures surface in `ConnectorRun`-style records and the document processing status; never a silent failure.
- CI failures are fail-closed: the pipeline blocks merge.

## 4. Testing strategy
- Unit tests for the job runner (enqueue, retry, failure recording).
- API tests for the async document processing flow.
- CI executes the full suite on every push; the baseline is 101 passing tests and must not decrease.

## 5. Migration plan
- No database schema change required for the job foundation (`ProcessingJob` already exists); a new Alembic revision is added only if job-record columns prove insufficient (nullable-additive).
- Compatibility: synchronous processing remains available via a settings flag during transition; removal of the synchronous path is a separate, explicitly announced change.
