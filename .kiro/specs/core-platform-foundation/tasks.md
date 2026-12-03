# Core Platform Foundation — Tasks

Status: `[x]` complete, `[~]` in progress, `[ ]` not started, `[!]` blocked.

## T-01 Dependency management
- [ ] Create `backend/requirements-dev.txt` (pytest, pytest-asyncio, pytest-cov, ruff, httpx)
- [ ] Generate and commit `requirements.lock` from a clean-venv freeze
- [ ] Verify `pip install -r requirements.txt` on a clean virtualenv succeeds

## T-02 Backend tooling
- [ ] Add `[tool.ruff]` config to `pyproject.toml` (line-length 100, py311)
- [ ] Run `ruff check backend` and fix findings (or document suppressions)
- [ ] Add `format` verification command and document it

## T-03 Frontend tooling
- [ ] Add ESLint with typescript + react-hooks plugins
- [ ] Add Vitest and write unit tests for `api/client.ts` and shared utilities
- [ ] Add `lint`, `test` scripts to `package.json`; keep `build` passing

## T-04 CI pipeline
- [ ] Create `.github/workflows/ci.yml` with backend + frontend + secret-scan jobs
- [ ] Add migration check step (alembic upgrade head against SQLite)
- [ ] Validate the workflow syntax (actionlint or dry run)

## T-05 Configuration hardening
- [ ] Move `pool_recycle` to `Settings` (`DB_POOL_RECYCLE`)
- [ ] Extend `masked_dict()` coverage for any new secret fields
- [ ] Add a CI guard for duplicated configuration literals

## T-06 Observability
- [ ] Implement database ping + storage check in `/health/ready`
- [ ] Correlation ID in health responses
- [ ] Document startup diagnostics

## T-07 Background-processing foundation
- [ ] Extend `ProcessingJob` usage into an enqueue API for document processing
- [ ] Implement worker loop with bounded retries and backoff
- [ ] Route document processing through jobs; keep synchronous fallback flag
- [ ] Add unit + API tests for the job path

## T-08 Verification and documentation
- [ ] Full backend suite green (>= 101 tests)
- [ ] Frontend build + lint + tests green
- [ ] Write `docs/phase-2/*` deliverables and completion report
- [ ] Update `docs/TECHNICAL_DEBT_REGISTER.md` (close TD-14..TD-19, TD-21)
