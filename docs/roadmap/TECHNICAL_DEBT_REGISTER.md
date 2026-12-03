# TenderForge — Roadmap Technical Debt Register

**Updated:** 2026-12-03 (Final Master Audit — Phases 0–19)

| ID | Origin | Description | Severity | Status | Target / Notes |
|---|---|---|---|---|---|
| TD-10 | Phase 0 | Missing resource-level ownership checks on 12 route modules | CRITICAL | **RESOLVED** | Fixed in Phase 0–3 Gate (`tenant.py` resolvers + `test_idor_isolation.py`) |
| TD-12 | Phase 0 | 24h JWT lifetime without token deny-list | MEDIUM | ACCEPTED_WITH_DOCUMENTED_RISK | Verified DB-backed `UserSession.is_revoked` enforced on every `authenticate_user()` call |
| TD-13 | Phase 0 | In-memory login rate limiter | MEDIUM | **RESOLVED** | Redis sliding-window rate limiter (`90d3fed`) |
| TD-15 | Phase 2 | Pyright errors on SQLAlchemy `Column[]` style (700 errors in latest `backend` run) | MEDIUM | OPEN | Gradually adopt `Mapped[]` across SQLAlchemy models |
| TD-19 | Phase 2 | Python `requirements.txt` uses version ranges | MEDIUM | OPEN | Lock dependencies when finalizing release |
| TD-20 | Phase 2 | Document processing synchronous in request thread | MEDIUM | **RESOLVED** | Phase 4 `DocumentJobService` + `async_mode=True` |
| TD-22 | Phase 2 | `ensure_default_workspace` auto-creates in production | MEDIUM | **RESOLVED** | Blocked in `ENVIRONMENT=production` (Phase 0–3 Gate) |
| TD-23 | Phase 2 | Static demo connector entries in frontend | LOW | **RESOLVED** | Phase 5 removed `defaultSources` in `ProcurementSourcesView.tsx` |
| TD-24 | Phase 2 | No global notification/toast system | MEDIUM | **RESOLVED** | Phase 12 `ToastProvider.tsx` + `NotificationService` |
| TD-25 | Phase 2 | No frontend ErrorBoundary | MEDIUM | **RESOLVED** | Phase 12 `ErrorBoundary.tsx` in `main.tsx` |
| TD-26 | Phase 2 | Docker live build & startup | MEDIUM | PARTIAL_BLOCKED | `docker compose config` & `backend/Dockerfile` build+run (`/health` 200) verified; `frontend/Dockerfile` base image pull blocked by registry TLS (`x509`) |
| TD-29 | Audit | Browser verification | MEDIUM | **RESOLVED** | Playwright Chromium E2E verified against live FastAPI + Vite preview (`PAGE_ERRORS=0`, exit 0) |
| TD-30 | Audit | Frontend Vitest unit/component & DOM interaction coverage | LOW | **RESOLVED** | Expanded to 13/13 Vitest tests across 3 files (`client.test.ts`, `Phase13_14.test.tsx`, `Phases15_19.test.tsx`) |
