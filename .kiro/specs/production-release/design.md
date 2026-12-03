# Design — Phase 19: Production Release Engineering

- `OperationsService.get_release_preflight(db)` evaluates environment configuration (`ENVIRONMENT`, `JWT_SECRET_KEY`, `STORAGE_LOCAL_PATH`, `CORS_ORIGINS`), Alembic migration state, and recent backup verification status.
- `.github/workflows/ci.yml` enforces backend pytest + ruff + alembic, and frontend vitest + lint + tsc + build gates.
- `OperationalReadinessView.tsx` displays live operational summary, backup verification trigger, and release preflight checks.
