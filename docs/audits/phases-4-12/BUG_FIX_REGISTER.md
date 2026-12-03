# Bug Fix Register — Phases 4–12 Independent Audit

| ID | Phase | Severity | Defect | Fix | Verification |
|---|---|---|---|---|---|
| AUD-01 | 5, 8, 11, 12 | CRITICAL | 6 route modules (`procurement_sources`, `opportunities`, `monitoring`, `market`, `bid_outcomes`, `knowledge`) used `get_current_user_claims` without `resolve_*` tenant isolation | Replaced with `authenticate_user` + `resolve_organization`/`resolve_source`/`resolve_opportunity`/`resolve_tender`/`resolve_amendment`/`resolve_knowledge_asset`/`resolve_submission` | `test_cross_tenant_idor_across_phases_5_to_12` PASSED |
| AUD-02 | 7 | HIGH | `TenderIntelligenceService.analyze_tender` bypassed `AIGateway` | Routed through `ai_gateway.extract_tender_intelligence` with honest `model_used` reporting | `ruff` + `test_tender_pipeline_with_mock_ai` PASSED |
| AUD-03 | 4 | MEDIUM | `DocumentJobService.recover_stale_jobs` not wired to FastAPI startup | Added `@app.on_event("startup")` hook in `backend/app/main.py` | `test_async_job_enqueue_idempotency_cancel_retry_and_recovery` PASSED |
| AUD-04 | 8, 9, 11 | MEDIUM | `compare_opportunities`, `analyze_requirement_coverage`, and `check_submission_gate` lacked HTTP routes; `submit_bid` didn't block on critical amendments | Exposed HTTP routes and enforced `check_submission_gate` (HTTP 409) in `bid_outcomes.py` | `test_critical_amendment_blocks_http_bid_submission` PASSED |
