# TenderForge — Enterprise Roadmap (Phases 0–19)

**Project:** TenderForge (*From Tender to Trustworthy Proposal*)  
**Current Verification Baseline:** `173` backend tests (`pytest tests -q`), `0` Ruff lint errors across `backend/` & `tests/`, `9/9` Vitest tests, `0` ESLint/TypeScript errors, clean Vite production build, Alembic `010_phase16_18_enterprise_platform (head)`.

> **Historical Note:** This file previously tracked only the Phases 4–12 planning roadmap (`IN_PROGRESS`/`NOT_STARTED`). Historical status is preserved in `docs/roadmap/phases/` and `CHANGELOG.md`; the table below reflects the current independently audited state through Phase 19.

| Phase | Title | Status | Key Outcome |
|---|---|---|---|
| 0–3 | Pre-Upgrade Gate | **VERIFIED** | Secure, tenant-isolated foundation (`131` baseline tests) |
| 4 | Document Intelligence | **FIXED_AND_VERIFIED** | Async jobs, OCR registry, versioning, hybrid search, prompt-injection defense (`AUD-04-001` fixed; live Tesseract OCR `BLOCKED`) |
| 5 | Procurement Connectors 2.0 | **VERIFIED** | Dynamic sources, SSRF hardening, deduplication, monitoring |
| 6 | ProofLink 2.0 & Evidence | **FIXED_AND_VERIFIED** | Evidence lifecycle, contradiction intelligence, approval invalidation (`AUD-06-001` fixed) |
| 7 | AI Gateway & Agents 2.0 | **VERIFIED** | Central AI gateway, prompt versioning, agent tool restrictions, evals |
| 8 | Opportunity Intelligence 2.0 | **FIXED_AND_VERIFIED** | Dynamic org profiles, 9D scoring, explainable bid/no-bid (`AUD-08-001` fixed) |
| 9 | Proposal Engineering 2.0 | **VERIFIED** | Grounded drafting, quality engine, immutable revisions, exports |
| 10 | Financial & Risk 2.0 | **VERIFIED** | Decimal BOQ, dynamic policies, scenarios, risk governance |
| 11 | Amendment Monitoring 2.0 | **VERIFIED** | Semantic diff, materiality rules, impact propagation, submission gate |
| 12 | Workflow & Collaboration 2.0 | **FIXED_AND_VERIFIED** | Unified state machines, human tasks, notifications, SLA, UI (`AUD-12-001` fixed) |
| 13 | Bid Finalization & Handover | **FIXED_AND_VERIFIED** | Fail-closed 8-domain readiness, version-bound approvals, SHA-256 packages, controlled handover |
| 14 | Outcome Intelligence & Learning | **FIXED_AND_VERIFIED** | Official verification trust model, `BidOutcomeRevision`, 5D debrief, governed learning |
| 15 | Portfolio Intelligence & Strategic Planning | **FIXED_AND_VERIFIED** | Org-level KPIs, Decimal currency grouping, deadline conflicts, gate-safe prioritization (`AUD-15-001` fixed) |
| 16 | Enterprise Integrations & Webhooks | **FIXED_AND_VERIFIED** | SSRF-checked connectors, `X-API-Key` auth & scopes, HMAC-SHA256 webhook dispatch/retry, CSV/JSON import (`AUD-16-001`..`004` fixed) |
| 17 | Advanced Governance & Compliance | **FIXED_AND_VERIFIED** | Versioned policies, SoD in `ApprovalService`, hash-chained audit logs, legal holds in `ExportService` (`AUD-17-001` fixed) |
| 18 | Platform Reliability & Backup/Restore | **FIXED_AND_VERIFIED** | Org-scoped operational metrics, `TenantTTLCache`, business-data ZIP backup + isolated SQLite restore (`AUD-18-001`..`002` fixed) |
| 19 | Release Engineering & Operational Readiness | **FIXED_AND_VERIFIED** | Live DB/storage release preflight, `.github/workflows/ci.yml`, Vitest UI suite (`AUD-19-001` fixed; live Docker/PostgreSQL/Browser `BLOCKED`) |
