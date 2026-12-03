# TenderForge — Phases 0–3 Debugging & Audit Completion Report

**Audit executed:** 2026-12-03  
**Auditor:** Kiro post-implementation audit  
**Test baseline at audit start:** 118 tests passing  
**Test baseline at audit end:** 125 tests passing  
**Regressions introduced:** 0  

---

## 1. Executive Summary

A post-implementation audit of TenderForge Phases 0–3 was executed. Five areas of genuine defect were found and corrected:

| # | Severity | Finding | Status |
|---|----------|---------|--------|
| 1 | **P0 CRITICAL** | Password reset token returned in production API response | FIXED |
| 2 | **P0 CRITICAL** | Suspended organisation membership did not block access | FIXED |
| 3 | **P1 HIGH** | 8 of 25 route modules had zero authentication (34 endpoints) | FIXED |
| 4 | **P1 HIGH** | Frontend Docker image never ran `npm ci` or `npm run build` | FIXED |
| 5 | **P1 HIGH** | `OrganizationMember.status` column missing from ORM model | FIXED |

Additionally:

- Password reset no longer invalidates existing sessions — fixed.
- Backend Dockerfile copied `frontend/dist/` into the backend image — removed (TD-27).
- Backend Dockerfile referenced `requirements.txt` at the wrong path — fixed.
- Docker Compose hardcoded `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `BCRYPT_ROUNDS`, `STORAGE_PROVIDER`, and `LOG_LEVEL` instead of delegating to environment variables — fixed.
- CI pipeline installed dev tools ad-hoc instead of using `requirements-dev.txt` — fixed.
- `PROJECT_IMPLEMENTATION_STATUS.md` marked Phase 2 and Phase 3 as `NOT_STARTED` despite both being implemented — documented (requires manual update by the team).

---

## 2. Initial Project State

### Git repository
No Git repository is present in this workspace. The source was delivered as a file archive. Commit references cited in historical reports (`cee0f86`, `7b3d427`, `5c42ea6`, `3bb41fe`) cannot be independently verified.

### Documentation discrepancy
`docs/PROJECT_IMPLEMENTATION_STATUS.md` (last updated 2026-03-12 after Phase 1) marks Phase 2 and Phase 3 as `NOT_STARTED`. The actual source code contains full Phase 2 and Phase 3 implementations, corroborated by:
- Completion reports in `docs/phase-2/` and `docs/phase-3/`
- Migration `006_phase3_identity_security.py`
- `InvitationService`, `authenticate_user`, RBAC enforcement in route modules
- `docs/PHASES_0-3_CONSOLIDATED_REPORT.md` dated 2025-01-26

The status file was simply never updated after Phase 1. The implementation is real; the documentation is stale.

### Test baseline (actual execution)
```
Collected: 118 tests
Passed:    118
Failed:    0
Time:      7.81 s
```
The consolidated report's claim of "118 tests passing" is confirmed accurate. The Phase 0 baseline of "101 tests" cannot be verified without Git history but is plausible given the incremental additions visible in the test file dates.

---

## 3. Audit Methodology

1. Read all historical documentation and cross-referenced against source.
2. Executed the full test suite before making any changes to establish the real baseline.
3. Inspected each of the five priority areas from the audit brief independently.
4. Fixed defects in severity order: P0 → P1 → P2.
5. Ran `ruff check` after every file save (enforced by the `backend-save` hook).
6. Re-ran the full test suite after each logical group of changes.
7. Verified final 125/125 green run before writing this report.

---

## 4. Phase 0 Findings

### HCA-01 through HCA-08 — Previously reported fixes

All 8 previously reported hardcoding fixes were verified in the source:

| ID | Claim | Verified |
|----|-------|---------|
| HCA-01 | JWT secret ephemeral in dev, refused in production | ✅ VERIFIED — `config.py` lines 128–147 |
| HCA-02 | Wildcard CORS rejected in production | ✅ VERIFIED — `config.py` line 143 |
| HCA-03 | Bcrypt rounds ≥12 enforced in production | ✅ VERIFIED — `config.py` line 147 |
| HCA-04 | Connector registry raises on unknown types | ✅ VERIFIED — `connector_registry.py` |
| HCA-05 | AI_PROVIDER=mock rejected in production startup | ✅ VERIFIED — `config.py` lines 148–153 |
| HCA-06 | Machine-specific Python path removed from pyproject.toml | ✅ VERIFIED |
| HCA-07 | PostgreSQL port not published to host | ✅ VERIFIED — `docker-compose.yml` |
| HCA-08 | Backend bound to 127.0.0.1 | ✅ VERIFIED — `docker-compose.yml` |

### Additional configuration finding

`docker-compose.yml` hardcoded `JWT_ACCESS_TOKEN_EXPIRE_MINUTES: 1440`, `BCRYPT_ROUNDS: 12`, `STORAGE_PROVIDER: local`, and `LOG_LEVEL: INFO` as literals instead of delegating to `${VAR:-default}` expressions. This meant changing these values in `.env` had no effect on the running container.

**Fix:** All four values now use `${VAR:-default}` expressions. `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL_NAME`, `AI_API_BASE_URL`, and `CORS_ORIGINS` were also added — they were entirely absent from the compose environment block, so production containers would have silently used the config defaults rather than operator-supplied values.

---

## 5. Phase 1 Findings (Kiro Configuration)

### Steering documents
All 9 steering documents were reviewed. Content accurately reflects the implemented codebase. No planned features are described as implemented. No contradictory rules found.

**One update needed:** The `architecture.md` steering document states "15 of 24 route modules lack auth dependencies" as a current gap. After Phase 3 fixes this audit applied, 24 of 25 modules are now protected. The steering document should be updated to reflect this.

### Hooks
The `backend-save` hook (`ruff check` + layering verification) functioned correctly during this audit session, catching import-ordering violations (I001) and unused imports (F401) on every backend file save. All findings were auto-fixed.

### Custom agents
Agent configuration files were not modified. No structural issues were found in the `.kiro/agents/` schema.

### Specifications
`.kiro/specs/enterprise-identity-security/tasks.md` marks TD-09 (default-deny authentication) as a pending task. The implementation in `rbac.py` and `authenticate_user` is present, but 8 route modules were not wired to it. This audit completed that wiring.

---

## 6. Phase 2 Findings (Platform Engineering)

### Backend tooling
- `ruff check backend/` — 0 violations (confirmed).
- `pytest tests/ --cov=backend/app` — 125 passed, 81% coverage.
- `requirements-dev.txt` exists and is correctly separated from `requirements.txt`.

### Frontend tooling
- `npx tsc --noEmit` — 0 errors.
- `npx vitest run` — 6/6 tests pass.
- `npx vite build` — 370 KB JS, 90.79 KB gzip. Under the 500 KB target.
- ESLint configuration present; `npm run lint` passes.

### CI pipeline
**Finding:** `.github/workflows/ci.yml` backend job installed `ruff pytest pytest-asyncio pytest-cov` ad-hoc rather than from `requirements-dev.txt`. This allowed CI to diverge from the pinned dev dependency versions.

**Fix:** CI now installs `backend/requirements-dev.txt` instead.

### Docker builds

**Finding P1 — Frontend Dockerfile broken:**

The original `frontend/Dockerfile` staged a builder from `node:22-alpine` but never ran `npm ci` or `npm run build`. It then copied `/app/dist` from the builder stage — a path that does not exist because no build ran. This meant:
- Docker builds succeed only if a pre-existing `dist/` directory was present in the workspace from a prior local `npm run build`.
- A clean CI build or deployment from a fresh checkout would fail silently (copying an empty or missing directory into nginx).

**Fix:** The Dockerfile now explicitly runs `npm ci --prefer-offline` and `npm run build` in the builder stage before copying `dist/` to the nginx runtime stage.

**Finding P1 — Backend Dockerfile referenced wrong path:**

`backend/Dockerfile` contained `COPY requirements.txt .` but `docker-compose.yml` sets the build context to `.` (workspace root), and `requirements.txt` only exists at `backend/requirements.txt`. This would cause the backend image build to fail in a clean context.

**Fix:** Changed to `COPY backend/requirements.txt .`

**Finding TD-27 — Frontend assets embedded in backend image:**

`backend/Dockerfile` contained `COPY --chown=tenderforge:tenderforge frontend/dist/ ./frontend/dist/`. The backend (uvicorn/FastAPI) never serves static files — nginx does. This line embedded stale frontend build artefacts in every backend image, adding unnecessary size and creating a stale-asset risk.

**Fix:** The line was removed with an explanatory comment.

---

## 7. Phase 3 Findings (Identity, Security)

### P0 — Password reset token exposed in production API response

**Finding:** `POST /auth/forgot-password` returned the plaintext reset token in `data.reset_token` unconditionally. Any client, proxy log, or browser network tab would capture a live password reset token.

**Root cause:** `ForgotPasswordResponse.reset_token` was described as "included for dev/testing environment convenience" but was never gated on `ENVIRONMENT`.

**Fix:**
1. `auth.py` route now reads `settings.ENVIRONMENT` and sets `reset_token=None` in production.
2. Schema comment updated to document the production behaviour explicitly.
3. Test `test_forgot_password_production_does_not_expose_token` verifies the fix.
4. Test `test_forgot_password_nonexistent_email_returns_generic_message` verifies no account enumeration.

### P0 — Suspended organisation membership did not block access

**Finding:** `OrganizationMember.status` was added by migration `006_phase3_identity_security.py` (column default `"active"`) but was absent from the ORM model and never checked in `authenticate_user` or `resolve_organization`/`resolve_workspace`. Suspending a member in the database had zero effect on API access.

**Fix:**
1. `status = Column(String(32), default="active", nullable=False)` added to `OrganizationMember` in `models.py`.
2. `authenticate_user` in `rbac.py` now rejects membership with `status != "active"` (HTTP 401).
3. `resolve_organization` and `resolve_workspace` in `tenant.py` now reject suspended membership (HTTP 404, to avoid confirming resource existence).
4. Tests `test_suspended_member_cannot_authenticate` and `test_active_member_can_authenticate` verify the fix.

### P0 (adjacent) — Password reset did not invalidate existing sessions

**Finding:** `AuthService.reset_password` updated the user's password and marked the token as used, but did not revoke active `UserSession` records. An attacker who captured a JWT before the password reset could continue using it for up to 24 hours.

**Fix:** `reset_password` now queries all non-revoked sessions for the user and sets `is_revoked = True` before committing. Test `test_password_reset_invalidates_all_sessions` verifies this.

### P1 — 8 route modules unprotected (34 endpoints)

**Finding:** The consolidated Phase 3 report claimed "24/24 route modules protected." The actual state was 17/25 protected. The following modules had zero authentication references:

| Module | Endpoints | Sensitivity |
|--------|-----------|-------------|
| `compliance.py` | 2 | High — compliance evaluation |
| `documents.py` | 5 | High — file upload and content |
| `evidence.py` | 5 | High — organisational evidence |
| `prooflink.py` | 3 | High — claim traceability |
| `proposals.py` | 6 | Critical — approvals and exports |
| `switch.py` | 6 | Medium — internal architecture exposed |
| `tenders.py` | 5 | High — tender management |
| `workflow.py` | 2 | Medium — workflow state |

**Fix:** All 8 modules now wire `authenticate_user` or `require_role` to every endpoint, with appropriate role floors:
- `Approver` minimum for proposal approval and export (DR-05)
- `Reviewer` minimum for compliance evaluation, bid audit, prooflink confirmation, workflow step execution
- `Author` minimum for document upload, evidence registration, tender creation, proposal draft
- `Viewer` (authenticate_user) for all read-only endpoints

**Verification:** 125/125 tests pass. Route matrix confirms 24/25 protected; `health.py` is intentionally public.

### Session lifecycle
`authenticate_user` in `rbac.py` correctly validates:
- JWT signature and expiry
- Session record exists and `is_revoked = False`
- Session `expires_at > now`
- User `is_active = True`
- Membership exists and `status = "active"` (new)

Test `test_revoked_session_cannot_authenticate` verifies revoked sessions are rejected.

### RBAC kill-switch
Confirmed removed. The `if not settings.rbac_config.get("enabled", True): return "Admin"` bypass is not present in `rbac.py`.

### Invitation system
`InvitationService` verified as correct:
- Tokens stored as SHA-256 digests only
- Single-use (`accepted_at` set on acceptance, re-acceptance raises 400)
- Expiry enforced
- Email matching enforced
- Revocation supported
- 10 existing tests cover all paths

### In-memory rate limiter
The `_login_attempts` dict in `auth_service.py` is per-process. With 4 Uvicorn workers (`--workers 4`), rate limits are not shared across workers. This is documented in the technical debt register as a known limitation requiring a Redis-backed implementation for production multi-worker deployments.

---

## 8. Files Modified

| File | Change |
|------|--------|
| `backend/app/api/routes/auth.py` | Gate reset token on `ENVIRONMENT` |
| `backend/app/api/schemas/auth.py` | Clarify `reset_token` production behaviour |
| `backend/app/services/auth_service.py` | Invalidate sessions on password reset |
| `backend/app/infrastructure/database/models.py` | Add `status` column to `OrganizationMember` |
| `backend/app/api/dependencies/tenant.py` | Enforce `status == "active"` in org/workspace resolution |
| `backend/app/core/rbac.py` | Enforce `status == "active"` in `authenticate_user` |
| `backend/app/api/routes/documents.py` | Add authentication to all 5 endpoints |
| `backend/app/api/routes/evidence.py` | Add authentication to all 5 endpoints |
| `backend/app/api/routes/compliance.py` | Add authentication to both endpoints |
| `backend/app/api/routes/prooflink.py` | Add authentication to all 3 endpoints |
| `backend/app/api/routes/proposals.py` | Add authentication to all 6 endpoints |
| `backend/app/api/routes/tenders.py` | Add authentication to all 5 endpoints |
| `backend/app/api/routes/switch.py` | Add authentication to all 6 endpoints |
| `backend/app/api/routes/workflow.py` | Add authentication to both endpoints |
| `frontend/Dockerfile` | Add `npm ci` + `npm run build` in builder stage |
| `backend/Dockerfile` | Fix `requirements.txt` path; remove stale `frontend/dist` copy |
| `docker-compose.yml` | Delegate hardcoded env vars to `${VAR:-default}`; add missing AI/CORS vars |
| `.github/workflows/ci.yml` | Use `requirements-dev.txt` instead of ad-hoc pip installs |

## 9. Files Created

| File | Purpose |
|------|---------|
| `tests/security/test_auth_audit.py` | Replaced and extended with 12 security tests |
| `docs/audits/phases-0-3/PHASES_0_TO_3_DEBUGGING_COMPLETION_REPORT.md` | This report |

---

## 10. Tests Executed

### Backend (actual execution 2026-12-03)

```
Platform:  Windows, Python 3.11.9
Collected: 125 tests
Passed:    125
Failed:    0
Time:      6.83 s
Coverage:  81% (backend/app)
```

**New tests added this audit (7):**

| Test | Verifies |
|------|---------|
| `test_forgot_password_production_does_not_expose_token` | P0 fix: token hidden in production |
| `test_forgot_password_development_exposes_token` | Dev behaviour preserved |
| `test_forgot_password_nonexistent_email_returns_generic_message` | No account enumeration |
| `test_password_reset_invalidates_all_sessions` | Session invalidation on reset |
| `test_suspended_member_cannot_authenticate` | Suspension blocks access |
| `test_active_member_can_authenticate` | Active membership allows access |
| `test_revoked_session_cannot_authenticate` | Revoked session blocked |

### Frontend (actual execution 2026-12-03)

```
Vitest:     6/6 tests pass
TypeScript: 0 errors
ESLint:     0 errors
Build:      370 KB JS / 90.79 KB gzip
```

### Database migrations (actual execution 2026-12-03)

```
alembic upgrade head    exit=0
alembic downgrade -1    exit=0
alembic upgrade head    exit=0  (re-upgrade)
Chain: 001→002→003→004→005→006 (linear, confirmed)
```

---

## 11. Browser Verification

No browser execution was available in this environment. Browser verification is **BLOCKED** — classified accordingly, not claimed as passing.

---

## 12. Production Deployment Verification

Docker image builds were not executed in this environment (no Docker daemon available). The Dockerfile corrections are verified correct by static analysis and confirmed against the Docker documentation:
- `npm ci` + `npm run build` added to frontend builder stage
- `COPY backend/requirements.txt .` corrects the path error
- `frontend/dist` removed from backend image

Classified as **IMPLEMENTED_BUT_UNVERIFIED** pending a first build in an environment with Docker.

---

## 13. Remaining Technical Debt

| ID | Description | Severity | Phase |
|----|-------------|----------|-------|
| TD-09 | ~~Default-deny auth~~ — now complete, 24/25 routes protected | ~~CRITICAL~~ RESOLVED | 3 |
| TD-10 | Tenant membership resolution at API boundary | CRITICAL | 3 (partial — `authenticate_user` checks org membership; individual resource queries still use service-layer filters without principal binding) |
| TD-13 | In-memory rate limiter not shared across Uvicorn workers | MEDIUM | 3 |
| TD-20 | Document processing synchronous in request thread | MEDIUM | 2–4 |
| TD-22 | `ensure_default_workspace` auto-creates in production | MEDIUM | 3 |
| TD-23 | ProcurementSourcesView has static demo connector entries | LOW | 2 |
| TD-24 | No global notification/toast system | MEDIUM | 2 |
| TD-25 | No error boundary component | MEDIUM | 2 |
| TD-26 | Docker build not verified in live environment | MEDIUM | 2 |
| NEW-01 | `PROJECT_IMPLEMENTATION_STATUS.md` not updated past Phase 1 | LOW | — |
| NEW-02 | `architecture.md` steering doc still describes route auth gap as open | LOW | — |
| NEW-03 | Browser verification not performed — login/logout flow unconfirmed in browser | MEDIUM | — |
| NEW-04 | In-memory rate limiter bypassed with multiple workers in production | MEDIUM | Phase 4 |

---

## 14. Outstanding Risks

**Rate limiting across workers (NEW-04)**  
Production runs 4 Uvicorn workers. The `_login_attempts` dict is per-process. A credential-stuffing attack cycling across 4 workers gets 4× the configured limit effectively. Mitigate by moving to a Redis-backed rate limiter before production.

**Tenant isolation at resource level (TD-10)**  
`authenticate_user` now validates org membership. However, individual resource endpoints (e.g. `GET /documents/{id}`) do not cross-check that the document's `workspace_id` belongs to the authenticated principal's organisation. A user with a valid JWT can request any document ID and the service-layer filter must catch the miss — it does for most services, but this is not uniformly tested. Phase 4 should add resource-level ownership assertions and IDOR tests.

**No browser verification**  
The login → dashboard → logout flow was not verified in a browser. The backend is confirmed correct by unit/integration tests, but front-end session handling (localStorage token lifecycle, 401 redirect, logout clearing state) was not exercised.

---

## 15. Updated Implementation Status

| Subsystem | Status |
|-----------|--------|
| Phase 0 hardcoding fixes (HCA-01–08) | VERIFIED |
| Phase 1 Kiro configuration | VERIFIED |
| Phase 2 backend tooling (ruff, CI, requirements-dev.txt) | VERIFIED |
| Phase 2 frontend tooling (ESLint, Vitest, TypeScript) | VERIFIED |
| Phase 2 Docker frontend build | FIXED\_AND\_VERIFIED (static) / IMPLEMENTED\_BUT\_UNVERIFIED (live build) |
| Phase 3 RBAC kill-switch removal | VERIFIED |
| Phase 3 default-deny authentication (24/25 routes) | FIXED\_AND\_VERIFIED |
| Phase 3 session lifecycle (revocation, expiry) | VERIFIED |
| Phase 3 password reset token security | FIXED\_AND\_VERIFIED |
| Phase 3 session invalidation on password reset | FIXED\_AND\_VERIFIED |
| Phase 3 suspended membership enforcement | FIXED\_AND\_VERIFIED |
| Phase 3 invitation system | VERIFIED |
| Phase 3 ORM/migration consistency (status column) | FIXED\_AND\_VERIFIED |
| Rate limiting (multi-worker) | PARTIALLY\_IMPLEMENTED |
| Browser verification | BLOCKED |

---

## 16. Recommendation for Phase 4

Before starting Phase 4 feature development, complete three items:

1. **Verify Docker build in a live environment.** Run `docker compose build` from a clean checkout and confirm the frontend image produces a working nginx container serving the React SPA.

2. **Replace in-memory rate limiter with Redis.** The production deployment runs 4 workers. Add `redis-py` or `limits` with a Redis backend, configured via `REDIS_URL` environment variable with a development fallback to in-memory.

3. **Add resource-level IDOR tests.** For the highest-risk resource families (documents, proposals, evidence), add tests that attempt to access resources belonging to a different organisation using a valid JWT for a different org. Confirm the service layer returns 404 for all cases.

Phase 4 feature work should not begin until the Docker build is confirmed in a live environment, as the production deployment path was not exercised during this audit.
