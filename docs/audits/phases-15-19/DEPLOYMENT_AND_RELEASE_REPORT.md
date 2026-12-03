# Deployment & Release Report — Phases 15–19

- Added `.github/workflows/ci.yml` enforcing backend (`ruff`, `alembic`, `pytest`) and frontend (`lint`, `typecheck`, `test`, `build`) quality gates.
- Added `/api/v1/operations/release-preflight` checking JWT secret, production secret safety, storage path, and CORS configuration.
- Live Docker container build/startup remains **BLOCKED** in sandbox (`open .docker\config.json: Access is denied`).
