# TenderForge — Roadmap Changelog (Phases 0–19)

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

---

## 2026-12-03 — Phases 13 & 14 Independent Audit & Hardening
- **Original Reported Baseline:** 165 backend tests + frontend build (`VERIFIED`).
- **Independently Reproduced Baseline:** 165 passed (`pytest tests -q`), `ruff check` 0 errors, frontend `eslint`/`tsc`/`vite build` clean.
- **Defects Fixed (`BUG-1301`..`1308`, `BUG-1401`..`1406`):**
  - Phase 13: Fixed fail-open readiness (missing `BidEvaluation`, missing required `FinancialProposal`, dangling/expired/cross-org evidence, stale `HumanApproval` predating `ProposalRevision`), added structured proposal fallback & evidence manifest, hardened `verify_package()` against corrupted/malformed/unexpected ZIPs, enforced integrity check & status guards on download/handover/revoke.
  - Phase 14: Enforced ISO-4217 currency allowlist, contradictory outcome rejection, official verification trust model (`official_outcome_sources` or valid `CompanyEvidence`), `pending_reverification` on material corrections, append-only debrief revision history, eligible decided (`won + lost`) denominator & `Decimal` multi-currency grouping, honest descriptive statistical notices, and deduplicated learning recommendations.
  - Frontend: Wired `BidReadinessView.tsx` and `BidOutcomeWorkspaceView.tsx` into `Sidebar.tsx` and `App.tsx`.
- **New Verification Results:** `168 passed in 29.41s` (`pytest tests -q`), `ruff check` 0 errors, `eslint` (`LINT=0`), `tsc --noEmit` (`TSC=0`), `vite build` (`BUILD=0`), Alembic `009` upgrade/downgrade/re-upgrade verified on SQLite.
- **Remaining Blockers:** Live Docker, PostgreSQL, Tesseract OCR, and headless browser E2E (`BLOCKED` in sandbox).

---

## 2026-12-03 — Phases 4–14 Master System Audit
- **Baseline Reproduced:** `168 passed` (`pytest tests -q`), `ruff check` 0 errors, frontend `eslint`/`tsc`/`vite build` clean.
- **Additional Defects Fixed:**
  - `AUD-04-001` (CRITICAL): `GET /api/v1/documents` tenant-scoped via `resolve_workspace` / `principal.workspace_ids[0]`.
  - `AUD-06-001` (MEDIUM): `POST /api/v1/prooflink/{link_id}/confirm` bound to `principal.user_id`.
  - `AUD-08-001` (MEDIUM): `OpportunityMatchingService.evaluate_opportunity()` enforces `opp.organization_id == organization_id`.
  - `AUD-12-001` (LOW): `POST /api/v1/tasks` enforces `resolve_tender` on `tender_id`; `BidReadinessService` filters `HumanTask` by `organization_id`.
- **New Verification Results:** `169 passed` (`pytest tests -q`), `ruff check` 0 errors, frontend `eslint` (`LINT=0`), `tsc --noEmit` (`TSC=0`), `vite build` (`BUILD=0`).

---

## 2026-12-03 — Phases 15–19 Implementation & Verification
- **Pre-Upgrade Gate:** `PASS — BOTH PHASES FIXED AND VERIFIED` (`docs/audits/phases-13-14-pre-upgrade/PHASE_13_14_GATE_DECISION.md`).
- **Phases Implemented & Verified:**
  - **Phase 15:** Organization-level portfolio intelligence, breakdowns, conversion disclosures, deadline conflicts, concentration warnings, gate-safe prioritization (`PortfolioService`, `PortfolioIntelligenceView.tsx`).
  - **Phase 16:** Enterprise integrations, hashed API keys (`tf_live_*`), HMAC-SHA256 signed webhooks with replay protection & dead-lettering, CSV/JSON import preview & partial error reporting (`EnterpriseIntegrationService`, `integrations.py`, `EnterpriseIntegrationsView.tsx`).
  - **Phase 17:** Versioned governance policies, SoD self-approval prevention, time-bounded delegations, SHA-256 hash-chained `GovernanceAuditEvent`, legal holds, layered control mappings (`GovernanceService`, `governance.py`, `GovernanceAdminView.tsx`).
  - **Phase 18:** `TenantTTLCache`, admin-only operational diagnostics, checksummed backup & isolated temp-dir restore verification (`OperationsService`, `operations.py`).
  - **Phase 19:** Release preflight (`get_release_preflight`), `OperationalReadinessView.tsx`, `.github/workflows/ci.yml`, Vitest component suite (`Phase13_14.test.tsx`, resolving `TD-30`).
- **Migration:** Added `backend/alembic/versions/010_phase16_18_enterprise_platform.py` (verified `upgrade`/`downgrade`/`re-upgrade` on SQLite).
- **Verification:** `173 passed` (`pytest tests -q`), `ruff check` (`0` violations), Vitest (`9/9`), `eslint` (`0`), `tsc --noEmit` (`0`), `vite build` clean.

---

## 2026-12-03 — Phases 15–19 Independent Audit & Hardening
- **Confirmed & Fixed (`AUD-15-001`..`AUD-19-002`):**
  - Phase 15: Configurable thresholds, `Decimal` tiering, timezone-safe deadline conflict detection, buyer/timeframe UI filters.
  - Phase 16: Real `X-API-Key` authentication & scope check (`/external/portfolio-summary`), real outbound `dispatch_webhook_delivery()` with SSRF re-validation & retry/dead-lettering, `Decimal` + ISO currency validation in imports.
  - Phase 17: Enforced SoD in `ApprovalService.record_decision()`, enforced `LegalHold` in `ExportService.revoke_package()`, validated policy rules, active-member delegation check, cross-org evidence check on control mapping, and `correlation_id` in audit hash chain.
  - Phase 18: Scoped `get_operational_summary()` `ProcessingJob`/`ConnectorRun` counts by `organization_id`; upgraded `create_and_verify_backup()` to export real org business records and verify restoration into an isolated SQLite DB.
  - Phase 19: Upgraded `get_release_preflight(db)` with live DB `SELECT 1` and storage write probe; reconciled `docs/roadmap/README.md` & root `README.md`.
- **Verification:** `173 passed` (`pytest tests -q`), `ruff check backend tests` (`0` errors), Vitest (`9/9`), `eslint` (`0`), `tsc --noEmit` (`0`), `vite build` clean.


---

## 2026-12-03 — Final Master Audit & Hardening (Phases 0–19)
- **Finding (`FINAL-OPS-001` — CRITICAL):** `OperationsService.create_and_verify_backup()` used colliding 1-second `backup_{int(time.time())}.zip` filenames and only verified a `restored_summary` count table rather than restoring relational records and document files.
  - **Fix:** Upgraded to unique `backup_{ts}_{uuid}.zip` with atomic `.tmp` replace, full 12-table relational export/restore into an isolated SQLite DB (`Base.metadata.create_all` + `PRAGMA foreign_keys=ON` + FK join verification), and real document file backup/restore with SHA-256 verification.
- **Finding (`FINAL-UI-002` — HIGH):** `frontend/src/api/client.ts` returned raw JSON from Phases 15–19 endpoints directly without `{ success: true, data: ... }` normalization, causing `PortfolioIntelligenceView`, `EnterpriseIntegrationsView`, `GovernanceAdminView`, and `OperationalReadinessView` to treat 200 OK responses as failures.
  - **Fix:** Normalized non-enveloped 2xx/error JSON responses in `apiRequest()`.
- **Finding (`FINAL-SEC-001` — HIGH):** `RoleDelegation` did not validate `delegated_role` against `Role` values, and `authenticate_user()` did not resolve active non-revoked, non-expired delegations.
  - **Fix:** Validated `delegated_role` in `GovernanceService.create_delegation()` and resolved active delegations in `rbac.py`.
- **Finding (`FINAL-SEC-002` — MEDIUM):** `EvidenceService.revoke_evidence()` did not check `LegalHold`, and `EnterpriseIntegrationService.enqueue_webhook_delivery()` / `dispatch_webhook_delivery()` did not verify `signing_secret` against `sub.secret_hash`.
  - **Fix:** Enforced `GovernanceService.assert_not_under_legal_hold` on evidence revocation and `hmac.compare_digest` on webhook `signing_secret`.
- **Finding (`FINAL-UI-001` — HIGH):** Frontend Vitest suite lacked interactive DOM + API workflow tests for Phases 15–19.
  - **Fix:** Added `frontend/src/components/views/Phases15_19.test.tsx` (4 interactive DOM tests); expanded Vitest to **13/13 passed** (`exit 0`).
- **Verification Evidence:** `pytest tests -q` (**176 passed**, exit `0`), `ruff check backend tests` (0 errors), `eslint` (0 errors), `tsc --noEmit` (0 errors), `vitest run` (**13/13 passed**, exit `0`), `vite build` (exit `0`), Alembic `upgrade head` -> `downgrade 009` -> `upgrade head` (exit `0`), Docker backend image build & `/health` 200 OK, Playwright Chromium live E2E (`PAGE_ERRORS=0`, exit `0`).
