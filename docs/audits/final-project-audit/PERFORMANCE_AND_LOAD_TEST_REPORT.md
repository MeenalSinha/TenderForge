# Performance & Load Test Report

**Audit Date:** 2026-12-03T22:25:00+05:30  
**Verdict:** `CONDITIONALLY_READY_WITH_DOCUMENTED_LIMITATIONS`

## Findings & Verification
Observed full 176-test backend suite completes in 60.77s; 13-test frontend Vitest suite in 7.46s; Vite production build in 9.13s. Dedicated multi-user load testing not executed in local single-node env (`BLOCKED`).

## Observed Verification Baseline (2026-12-03T22:25:00+05:30)
- **Backend pytest**: `pytest tests -q` -> **176 passed** (exit code `0`)
- **Ruff lint**: `ruff check backend tests` -> **0 errors** (exit code `0`)
- **Pyright**: `.venv\Scripts\pyright.exe backend` -> **700 errors, 0 warnings** (SQLAlchemy `Column[]` typing debt `TD-15`)
- **Frontend ESLint**: `npm run lint` -> **0 errors** (exit code `0`)
- **Frontend TypeScript**: `npm run typecheck` -> **0 errors** (exit code `0`)
- **Frontend Vitest**: `npm test` -> **13 passed across 3 files** (exit code `0` outside sandbox; sandbox blocks parent `Downloads/package.json` probe)
- **Frontend Vite Build**: `npm run build` -> **built cleanly** (exit code `0`)
- **Alembic**: `upgrade head` -> `downgrade 009_phase13_14_finalization_outcomes` -> `upgrade head` -> **exit code `0`** (`010_phase16_18_enterprise_platform (head)`)
- **Docker**: `docker compose config --quiet` (`exit 0`), `backend/Dockerfile` built & ran as `uid=1001(tenderforge)` with `/health` HTTP 200 OK; `frontend/Dockerfile` pull of `node:22-alpine`/`nginx:1.27-alpine` **BLOCKED** by corporate registry TLS (`x509: certificate signed by unknown authority`)
- **PostgreSQL**: Local `localhost:5432` accepting connections, live DB test **BLOCKED** (interactive password credentials not configured in environment)
- **Browser E2E**: Playwright Chromium against live FastAPI + Vite preview -> `TITLE=TenderForge — From Tender to Trustworthy Proposal`, `PAGE_ERRORS=0` (exit code `0`)
- **OCR**: Live Tesseract OCR **BLOCKED** (`tesseract` binary not installed; `NoopOCRProvider` / `TesseractOCRProvider` fail-closed verified)
