# TenderForge — Roadmap Changelog (Phases 4–12)

## 2026-12-03 — Phase 0–3 Pre-Upgrade Gate
- **Finding:** 11 route modules (`analytics`, `bid_decision`, `compliance`, `deadlines`, `financial`, `optimizations`, `portfolio`, `prooflink`, `risks`, `switch`, `workflow`) and `tenders.py` did not invoke `resolve_workspace` / `resolve_organization` on resource IDs (TD-10).
- **Affected Module:** `backend/app/api/dependencies/tenant.py`, `backend/app/api/routes/*.py`.
- **Severity:** CRITICAL (Cross-tenant IDOR).
- **Fix:** Added `resolve_tender`, `resolve_proposal`, `resolve_financial_proposal`, `resolve_risk`, `resolve_prooflink`, `resolve_bid_evaluation`, `resolve_optimization` in `tenant.py` and wired them into all 12 route modules.
- **Verification Evidence:** `tests/security/test_idor_isolation.py` (extended to all 12 modules) + 131/131 pytest pass + `ruff check backend` 0 errors.

---

- **Finding:** `ensure_default_workspace` could auto-create `"Default Organization"` and `"Default Workspace"` in production (TD-22).
- **Affected Module:** `backend/app/services/document_service.py`.
- **Severity:** MEDIUM.
- **Fix:** Guarded `ensure_default_workspace` to raise `ValueError` when `settings.ENVIRONMENT.lower() == "production"`.
- **Verification Evidence:** `test_ensure_default_workspace_blocked_in_production` in `tests/security/test_idor_isolation.py`.
