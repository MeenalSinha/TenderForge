# Technical Debt Register Update — Phase 2

**Date:** 2025-01-26  
**Update type:** Phase 2 closure + Phase 3 planning  

---

## Items Closed in Phase 2

### TD-14 — Backend linter (ruff)
- **Status:** ✅ Closed
- **Resolution:** `pyproject.toml` `[tool.ruff]` configured with 50+ rule families, 386 violations fixed, CI enforces `ruff check backend` on every push

### TD-15 — Backend type checker
- **Status:** ✅ Partially closed (ruff ANN rules), mypy strict mode deferred to TD-22
- **Resolution:** ruff type annotation rules (ANN family) now enforce annotation coverage. Full `mypy --strict` integration deferred to avoid blocking Phase 3; tracked as TD-22.

### TD-16 — Frontend ESLint
- **Status:** ✅ Closed
- **Resolution:** `frontend/.eslintrc.cjs` strict config created, 135 violations fixed, `npm run lint` → 0 errors, CI enforces on every push

### TD-17 — Frontend test runner (Vitest)
- **Status:** ✅ Closed (foundation), TD-23 tracks expansion
- **Resolution:** Vitest 2.1.8 configured with jsdom + React Testing Library, 6 `apiRequest` tests passing. Component-level tests tracked as TD-23.

### TD-18 — CI for backend
- **Status:** ✅ Closed
- **Resolution:** `.github/workflows/ci.yml` backend job: Python 3.11+3.12 matrix, install → ruff → pytest

### TD-19 — CI for frontend
- **Status:** ✅ Closed
- **Resolution:** `.github/workflows/ci.yml` frontend job: Node 18+20+22 matrix, install → tsc → lint → build → vitest

### TD-21 — Hardcoded DB pool_recycle
- **Status:** ✅ Closed
- **Resolution:** `DB_POOL_RECYCLE: int = 1800` added to `Settings`, consumed by `get_db_engine()`

---

## Items Remaining (Phase 3 Target)

### TD-01 — Default-deny authentication
- **Phase:** 3 (next)
- **Description:** 15 of 24 route modules lack `authenticate_user` dependency. All routes must require authentication before Phase 3 completion.
- **Scope:** `analytics.py`, `bid_intelligence.py`, `compliance.py`, `document_analysis.py`, `document_management.py`, `evidence_prooflink.py`, `financial_intelligence.py`, `integrations.py`, `organizations.py`, `procurement_connectors.py`, `proposal_engineering.py`, `risk_amendment.py`, `switch_room.py`, `tender_management.py`, `workspace_management.py`
- **Impact:** Highest security risk — anonymous API access to all business data

### TD-02 — Tenant membership resolution
- **Phase:** 3
- **Description:** Service queries filter by `organization_id`/`workspace_id` but do not validate that the authenticated user belongs to the target organisation. A user with any valid JWT can access any organisation's data by supplying the right ID.
- **Scope:** All service methods that accept `organization_id` or `workspace_id` as parameters
- **Impact:** Tenant isolation gap — IDOR vulnerability across all tenants

### TD-03 — RBAC enforcement on all endpoints
- **Phase:** 3
- **Description:** `require_role()` dependency not applied to business operation routes. Any authenticated user can perform admin actions.
- **Scope:** Routes that modify organizations, users, approvals, audit records
- **Impact:** Privilege escalation vulnerability

### TD-04 — RBAC kill-switch removal
- **Phase:** 3
- **Description:** `rbac.enabled = false` returns "Admin" for all users (security steering). Must be replaced with always-on enforcement.
- **Scope:** `backend/app/core/config.py`, RBAC middleware
- **Impact:** Security steering violation — kill-switch must not exist in production

### TD-05 — Organisation invitation system
- **Phase:** 3
- **Description:** No invitation tokens, no membership workflow. Users are added directly by admin without audit trail or expiry.
- **Scope:** New `invitations` table, invitation service, invitation routes
- **Impact:** Missing enterprise onboarding security (domain rule DR-11)

### TD-06 — Switch room tenant validation
- **Phase:** 3
- **Description:** Switch room (real-time collaboration) lacks tenant membership checks.
- **Scope:** `backend/app/integrations/switch/`
- **Impact:** Cross-tenant data leakage in real-time features

---

## Items Remaining (Phase 4+)

### TD-20 — Move mock provider check to startup guard
- **Phase:** 3
- **Description:** `AI_PROVIDER=mock` check in production startup could be centralized with other provider guards.
- **Scope:** `backend/app/core/config.py` startup validation
- **Impact:** Minor, cosmetic consistency improvement

### TD-22 — Backend mypy strict mode
- **Phase:** 3 (stretch goal)
- **Description:** ruff ANN rules enforce annotation presence; mypy would catch type inconsistencies. Config scaffolding deferred.
- **Scope:** `mypy.ini` or `pyproject.toml [tool.mypy]`, CI integration
- **Impact:** Improves type safety but no immediate runtime risk

### TD-23 — Frontend component test suite
- **Phase:** 3+
- **Description:** Vitest configured, only 6 API client tests exist. View components (30 total) have no test coverage.
- **Scope:** `frontend/src/components/views/*.tsx` — target: 1 happy path + 1 error state per view
- **Impact:** No regression detection for frontend functionality

### TD-24 — Global notification system
- **Phase:** 3
- **Description:** Important actions (upload complete, proposal saved, error) produce no user feedback (noted in frontend design steering). ToastProvider pattern needed.
- **Scope:** `frontend/src/components/common/Toast.tsx`, global context
- **Impact:** UX quality, not security or correctness

### TD-25 — Background job queue (Celery/ARQ)
- **Phase:** 4+
- **Description:** Document parsing and AI extraction hold the HTTP request open. Database steering notes this must be separated into background jobs.
- **Scope:** ARQ or Celery worker, Redis dependency, async task status tracking
- **Impact:** Performance and reliability under load

---

## Register Summary

| ID | Title | Phase | Priority |
|----|-------|-------|---------|
| TD-01 | Default-deny authentication | 3 | 🔴 Critical |
| TD-02 | Tenant membership resolution | 3 | 🔴 Critical |
| TD-03 | RBAC enforcement on all endpoints | 3 | 🔴 High |
| TD-04 | RBAC kill-switch removal | 3 | 🔴 High |
| TD-05 | Organisation invitation system | 3 | 🟡 Medium |
| TD-06 | Switch room tenant validation | 3 | 🟡 Medium |
| TD-20 | Mock provider startup guard | 3 | 🟢 Low |
| TD-22 | Backend mypy strict mode | 3+ | 🟡 Medium |
| TD-23 | Frontend component tests | 3+ | 🟡 Medium |
| TD-24 | Global notification system | 3+ | 🟢 Low |
| TD-25 | Background job queue | 4+ | 🟡 Medium |

---

## Closed Register Archive

| ID | Title | Phase Closed | Method |
|----|-------|-------------|--------|
| TD-07 | Default JWT secret | 0 | Config.py startup guard + ephemeral dev secret |
| TD-08 | Wildcard CORS | 0 | Explicit origin list, production guard |
| TD-09 | Mock AI silent fallback in production | 0 | Production startup guard |
| TD-10 | Unknown connector silent fallback | 0 | Raise `ValueError` on unknown type |
| TD-11 | Exposed PostgreSQL port | 0 | Port unpublished in Docker Compose |
| TD-12 | Exposed backend port | 0 | Bound to 127.0.0.1 |
| TD-13 | Machine path in pyproject.toml | 0 | Removed absolute paths |
| TD-14 | Backend ruff linter | 2 | 386 violations fixed, CI enforced |
| TD-15 | Backend type annotations | 2 | ruff ANN rules (mypy deferred to TD-22) |
| TD-16 | Frontend ESLint | 2 | 135 violations fixed, CI enforced |
| TD-17 | Frontend Vitest setup | 2 | 6 tests passing, foundation established |
| TD-18 | Backend CI | 2 | GitHub Actions, Python 3.11+3.12 matrix |
| TD-19 | Frontend CI | 2 | GitHub Actions, Node 18+20+22 matrix |
| TD-21 | Hardcoded DB pool_recycle | 2 | Moved to `settings.DB_POOL_RECYCLE` |

---

**Register maintained by:** Kiro Architecture Agent  
**Last updated:** 2025-01-26 (Phase 2 close)
