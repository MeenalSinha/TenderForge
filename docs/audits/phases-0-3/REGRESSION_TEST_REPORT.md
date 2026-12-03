# TenderForge — Regression Test Report

**Executed:** 2026-12-03  
**Environment:** Windows, Python 3.11.9, pytest 9.2.0

---

## Backend Test Results

### Pre-audit baseline (actual execution)
```
Collected: 118 tests
Passed:    118
Failed:    0
Time:      7.81 s
```

### Post-audit final (actual execution)
```
Collected: 125 tests
Passed:    125
Failed:    0
Time:      6.83 s
```

Net new tests: **+7** (all in `tests/security/test_auth_audit.py`)  
Regressions introduced: **0**

---

## New Tests Added This Audit

| Test | File | What it verifies |
|------|------|-----------------|
| `test_forgot_password_production_does_not_expose_token` | `test_auth_audit.py` | P0 fix: `reset_token is None` in production |
| `test_forgot_password_development_exposes_token` | `test_auth_audit.py` | Dev behaviour preserved |
| `test_forgot_password_nonexistent_email_returns_generic_message` | `test_auth_audit.py` | No account enumeration |
| `test_password_reset_invalidates_all_sessions` | `test_auth_audit.py` | All active sessions revoked on reset |
| `test_suspended_member_cannot_authenticate` | `test_auth_audit.py` | Suspension blocks authenticate_user |
| `test_active_member_can_authenticate` | `test_auth_audit.py` | Active membership passes authenticate_user |
| `test_revoked_session_cannot_authenticate` | `test_auth_audit.py` | Revoked session rejected |

---

## Coverage (post-audit)

```
TOTAL  7375 statements  1398 missed  81% coverage
```

Key service coverage:
| Module | Coverage |
|--------|---------|
| `auth_service.py` | 95% |
| `security_auth.py` | 100% |
| `rbac.py` | ~90% |
| `invitation_service.py` | 91% |
| `bid_decision_service.py` | 87% |
| `financial_service.py` | 93% |
| `proposal_service.py` | 97% |

---

## Frontend Test Results

```
Test runner:  Vitest 2.0.5
Collected:    6 tests (src/api/client.test.ts)
Passed:       6
Failed:       0
Time:         2.21 s
TypeScript:   0 errors (tsc --noEmit)
ESLint:       0 violations
Build:        370 KB JS / 90.79 KB gzip
```

---

## Migration Cycle Test

```
DATABASE_URL=sqlite:///./temp_migration_test.db

alembic upgrade head    exit=0  ✅
alembic downgrade -1    exit=0  ✅
alembic upgrade head    exit=0  ✅
```

---

## Ruff Lint

```
ruff check backend/    0 violations
```

---

## Route Protection Matrix Verification

```
Protected:    24 / 25 route modules
Unprotected:  1  / 25 (health.py — intentionally public)
```

---

## Tests Not Executed

| Category | Reason | Classification |
|----------|--------|---------------|
| Browser / E2E tests | No browser in audit environment | BLOCKED |
| PostgreSQL migration tests | No PostgreSQL instance available | BLOCKED |
| Docker live build | No Docker daemon | BLOCKED |
| Live AI provider integration | No AI credentials in environment | BLOCKED |
| Load / performance tests | Out of scope for this audit | NOT_STARTED |

---

## Historical Test Count Reconciliation

| Report | Claimed count | Verified |
|--------|--------------|---------|
| Phase 0 completion report | 101 tests | Cannot verify — no Git history |
| Phase 1 completion report | 101 tests | Cannot verify — no Git history |
| Consolidated Phase 0–3 report | 118 tests | ✅ CONFIRMED by actual execution |
| This audit (post-fix) | 125 tests | ✅ CONFIRMED by actual execution |

The consolidated report's test count (118) is accurate. Phase 0/1 counts of 101 are plausible but unverifiable without Git history.
