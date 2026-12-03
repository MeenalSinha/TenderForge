# CI Pipeline Audit (Phase 19)

Audited `.github/workflows/ci.yml`: executes `ruff check backend tests`, `alembic` upgrade/downgrade/re-upgrade, `pytest tests -q`, `npm ci`, `npm run lint`, `npm run typecheck`, `npm test`, and `npm run build`. `ruff check backend tests` was verified locally (`RUFF_EXIT=0`).
