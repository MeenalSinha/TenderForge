# TenderForge — Technical Debt Register

**Updated:** 2026-03-12 (Phase 0)

Status values: `OPEN` | `IN_PROGRESS` | `RESOLVED`

| ID | Phase found | Category | Description | Severity | Status | Linked finding | Phase to resolve |
|---|---|---|---|---|---|---|---|
| TD-01 | 0 | Security | Default JWT secret shipped in code | CRITICAL | **RESOLVED** Phase 0 | HCA-01 | 0 |
| TD-02 | 0 | Security | Wildcard CORS in .env.example | HIGH | **RESOLVED** Phase 0 | HCA-02 | 0 |
| TD-03 | 0 | Security | Weak bcrypt in production (no guard) | HIGH | **RESOLVED** Phase 0 | HCA-03 | 0 |
| TD-04 | 0 | Security | Silent mock-connector fallback | HIGH | **RESOLVED** Phase 0 | HCA-04 | 0 |
| TD-05 | 0 | Security | Mock AI default in production | HIGH | **RESOLVED** Phase 0 | HCA-05 | 0 |
| TD-06 | 0 | Infrastructure | Machine-specific Python path in pyproject.toml | MEDIUM | **RESOLVED** Phase 0 | HCA-06 | 0 |
| TD-07 | 0 | Infrastructure | DB port exposed to all interfaces in Compose | HIGH | **RESOLVED** Phase 0 | HCA-07 | 0 |
| TD-08 | 0 | Infrastructure | Backend port exposed to all interfaces in Compose | MEDIUM | **RESOLVED** Phase 0 | HCA-08 | 0 |
| TD-09 | 0 | Security | 15 of 24 route modules lack authentication | CRITICAL | OPEN | HCA-11 | 3 |
| TD-10 | 0 | Security | No membership verification on tenant-scoped writes | CRITICAL | OPEN | — | 3 |
| TD-11 | 0 | Security | RBAC kill-switch (`rbac.enabled: false` → Admin) | HIGH | OPEN | — | 3 |
| TD-12 | 0 | Security | Access token lifetime 24 h, no deny-list | MEDIUM | OPEN | — | 3 |
| TD-13 | 0 | Security | Login rate-limit configured but not enforced | MEDIUM | OPEN | — | 3 |
| TD-14 | 0 | Quality | No Python linting (ruff/flake8) | MEDIUM | OPEN | — | 2 |
| TD-15 | 0 | Quality | No Python type-check in CI | MEDIUM | OPEN | — | 2 |
| TD-16 | 0 | Quality | No frontend lint (ESLint) | MEDIUM | OPEN | FE-02 | 2 |
| TD-17 | 0 | Quality | No frontend unit tests (Vitest/Jest) | HIGH | OPEN | FE-01 | 2 |
| TD-18 | 0 | Automation | No CI pipeline | HIGH | OPEN | INF-06 | 2 |
| TD-19 | 0 | Infrastructure | Python requirements.txt uses version ranges, no lock | MEDIUM | OPEN | INF-05 | 2 |
| TD-20 | 0 | Architecture | Document processing synchronous in request thread | MEDIUM | OPEN | — | 2–4 |
| TD-21 | 0 | Database | `pool_recycle=1800` hardcoded in session.py | LOW | OPEN | DB-05 | 2 |
| TD-22 | 0 | Database | `ensure_default_workspace` auto-creates in production | MEDIUM | OPEN | DB-02 | 3 |
| TD-23 | 0 | Frontend | ProcurementSourcesView has static demo connector entries | LOW | OPEN | FE-04 | 2 |
| TD-24 | 0 | Frontend | No global notification/toast system | MEDIUM | OPEN | FE-08 | 2 |
| TD-25 | 0 | Frontend | No error boundary component | MEDIUM | OPEN | FE-06 | 2 |
| TD-26 | 0 | Infrastructure | Docker build not verified during audit | MEDIUM | OPEN | INF-09 | 2 |
| TD-27 | 0 | Infrastructure | Frontend build artefact copied into backend image at build time | MEDIUM | OPEN | INF-04 | 2 |
