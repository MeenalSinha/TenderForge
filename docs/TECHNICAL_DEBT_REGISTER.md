# TenderForge — Technical Debt Register

**Updated:** 2026-12-03 (after Phases 0–3 post-implementation audit)

Status values: `OPEN` | `IN_PROGRESS` | `RESOLVED`

| ID | Phase found | Category | Description | Severity | Status | Notes |
|---|---|---|---|---|---|---|
| TD-01 | 0 | Security | Default JWT secret shipped in code | CRITICAL | **RESOLVED** Phase 0 | Ephemeral dev secret + production guard |
| TD-02 | 0 | Security | Wildcard CORS in .env.example | HIGH | **RESOLVED** Phase 0 | Explicit origin list |
| TD-03 | 0 | Security | Weak bcrypt in production (no guard) | HIGH | **RESOLVED** Phase 0 | ≥12 enforced at startup |
| TD-04 | 0 | Security | Silent mock-connector fallback | HIGH | **RESOLVED** Phase 0 | Raise on unknown types |
| TD-05 | 0 | Security | Mock AI default in production | HIGH | **RESOLVED** Phase 0 | Production startup guard |
| TD-06 | 0 | Infrastructure | Machine-specific Python path in pyproject.toml | MEDIUM | **RESOLVED** Phase 0 | Removed |
| TD-07 | 0 | Infrastructure | DB port exposed to all interfaces | HIGH | **RESOLVED** Phase 0 | Internal network only |
| TD-08 | 0 | Infrastructure | Backend port exposed to all interfaces | MEDIUM | **RESOLVED** Phase 0 | Bound to 127.0.0.1 |
| TD-09 | 0 | Security | 15 of 24 route modules lack authentication | CRITICAL | **RESOLVED** Audit 2026-12-03 | 24/25 now protected; health.py intentionally public |
| TD-10 | 0 | Security | No membership verification on tenant-scoped writes | CRITICAL | IN_PROGRESS | authenticate_user validates org membership; individual resource ownership check not uniform |
| TD-11 | 0 | Security | RBAC kill-switch (`rbac.enabled: false` → Admin) | HIGH | **RESOLVED** Phase 3 | Removed from rbac.py |
| TD-12 | 0 | Security | Access token lifetime 24 h, no deny-list | MEDIUM | OPEN | Sessions are revoked on logout and password reset; full deny-list deferred |
| TD-13 | 0 | Security | Login rate-limit not shared across workers | MEDIUM | OPEN | In-memory dict; not effective with ≥2 Uvicorn workers |
| TD-14 | 0 | Quality | No Python linting (ruff/flake8) | MEDIUM | **RESOLVED** Phase 2 | ruff configured; 0 violations |
| TD-15 | 0 | Quality | No Python type-check in CI | MEDIUM | OPEN | mypy/pyright not yet configured |
| TD-16 | 0 | Quality | No frontend lint (ESLint) | MEDIUM | **RESOLVED** Phase 2 | .eslintrc.cjs; 0 violations |
| TD-17 | 0 | Quality | No frontend unit tests (Vitest) | HIGH | **RESOLVED** Phase 2 | 6 tests for apiRequest |
| TD-18 | 0 | Automation | No CI pipeline | HIGH | **RESOLVED** Phase 2 | .github/workflows/ci.yml |
| TD-19 | 0 | Infrastructure | Python requirements.txt uses version ranges | MEDIUM | OPEN | No lock file; pip-compile not yet adopted |
| TD-20 | 0 | Architecture | Document processing synchronous in request thread | MEDIUM | OPEN | Deferred to Phase 4+ |
| TD-21 | 0 | Database | `pool_recycle=1800` hardcoded | LOW | **RESOLVED** Phase 2 | Moved to settings.DB_POOL_RECYCLE |
| TD-22 | 0 | Database | `ensure_default_workspace` auto-creates in production | MEDIUM | OPEN | Risk: phantom orgs in production |
| TD-23 | 0 | Frontend | ProcurementSourcesView has static demo connector entries | LOW | OPEN | FE-04 |
| TD-24 | 0 | Frontend | No global notification/toast system | MEDIUM | OPEN | FE-08 |
| TD-25 | 0 | Frontend | No error boundary component | MEDIUM | OPEN | FE-06 |
| TD-26 | 0 | Infrastructure | Docker build not verified during audit | MEDIUM | OPEN | Dockerfiles fixed; live build not executed in audit environment |
| TD-27 | 0 | Infrastructure | Frontend build artefact copied into backend image | MEDIUM | **RESOLVED** Audit 2026-12-03 | Removed from backend/Dockerfile |
| NEW-01 | Audit | Security | Password reset token returned in production API response | CRITICAL | **RESOLVED** Audit 2026-12-03 | Gated on ENVIRONMENT; sessions invalidated |
| NEW-02 | Audit | Security | OrganizationMember.status absent from ORM model | CRITICAL | **RESOLVED** Audit 2026-12-03 | Column added; suspension enforced in auth and tenant resolution |
| NEW-03 | Audit | Infrastructure | Backend Dockerfile referenced wrong requirements.txt path | HIGH | **RESOLVED** Audit 2026-12-03 | Fixed to backend/requirements.txt |
| NEW-04 | Audit | Security | In-memory rate limiter bypassed with multiple workers | MEDIUM | OPEN | Needs Redis-backed implementation before production |
| NEW-05 | Audit | Infrastructure | Docker Compose hardcoded AI/CORS/token env vars | MEDIUM | **RESOLVED** Audit 2026-12-03 | All replaced with ${VAR:-default} |
| NEW-06 | Audit | Quality | CI installed dev tools ad-hoc, not from requirements-dev.txt | LOW | **RESOLVED** Audit 2026-12-03 | Now uses pip install -r backend/requirements-dev.txt |
| NEW-07 | Audit | Documentation | PROJECT_IMPLEMENTATION_STATUS.md not updated past Phase 1 | LOW | **RESOLVED** Audit 2026-12-03 | Updated to reflect actual state |
| NEW-08 | Audit | Testing | Resource-level IDOR tests incomplete | MEDIUM | OPEN | Phase 4: add per-resource cross-tenant access tests |
| NEW-09 | Audit | Testing | Browser verification not performed | MEDIUM | OPEN | No browser available in audit environment |
