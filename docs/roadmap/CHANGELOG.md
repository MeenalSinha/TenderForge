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

---

## 2026-12-03 — Phases 4–12 Independent Audit & Hardening
- **Finding (AUD-01):** 6 route modules (`procurement_sources`, `opportunities`, `monitoring`, `market`, `bid_outcomes`, `knowledge`) used `get_current_user_claims` without `resolve_*` tenant checks.
- **Severity:** CRITICAL (Cross-tenant IDOR).
- **Fix:** Wired `authenticate_user` + `resolve_organization`/`resolve_source`/`resolve_opportunity`/`resolve_tender`/`resolve_amendment`/`resolve_knowledge_asset`/`resolve_submission` across all 6 modules.
- **Finding (AUD-02):** `TenderIntelligenceService.analyze_tender` bypassed `AIGateway`.
- **Severity:** HIGH.
- **Fix:** Routed extraction through `ai_gateway.extract_tender_intelligence()` with honest `model_used` reporting.
- **Finding (AUD-03 / AUD-04):** Wired `recover_stale_jobs()` on startup, exposed `/opportunities/compare`, `/proposals/{id}/coverage`, `/tenders/{id}/submission-gate`, and enforced critical-amendment submission gate (HTTP 409) in `submit_bid`.
- **Verification Evidence:** `tests/security/test_phases_4_12_audit_regression.py` (2/2 passed), full `pytest tests -q` (160 passed), `ruff check backend` (0 violations).

---

## 2026-12-03 — Phases 13 & 14 Implementation & Verification
- **Phase 13:** Implemented `BidReadinessService`, versioned `BidReadinessAssessment`, tamper-evident `BidPackage`/`BidPackageArtifact`/`BidHandoverRecord` in `ExportService`, `bid_finalization.py` routes, and `BidReadinessView.tsx`.
- **Phase 14:** Extended `BidOutcomeService` & `bid_outcomes.py` with validation, provenance, append-only `BidOutcomeRevision`, `BidDebrief`, `BidLearningRecommendation` (human-reviewed), and `BidOutcomeWorkspaceView.tsx`.
- **Migration:** `009_phase13_14_finalization_outcomes.py` verified (`upgrade` -> `downgrade` -> `re-upgrade` on SQLite).
- **Verification Evidence:** `pytest tests -q` (165 passed), `ruff check backend` (0 violations), `frontend` `eslint`/`tsc`/`vite build` (0 errors).
