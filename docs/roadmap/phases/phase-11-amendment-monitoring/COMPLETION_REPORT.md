# Phase 11 — Completion Report: Tender Amendment & Continuous Monitoring 2.0

**Status:** **VERIFIED**  
**Date:** 2026-12-03

- Added idempotent deduplication on `(tender_id, amendment_number)` in `AmendmentService.record_amendment()`.
- Extended critical amendment invalidation to both `HumanApproval` and `Proposal.status` (`approved -> drafting`).
- Added `AmendmentService.check_submission_gate()` blocking submission until all critical amendments are human-acknowledged.
- Verified with `tests/unit/test_phase11_amendment_monitoring.py` (1/1 passed).
