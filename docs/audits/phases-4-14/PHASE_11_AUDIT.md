# Phase 11 Audit — Amendment Monitoring & Continuous Monitoring

- **Scope:** `amendment_service.py`, `tender_monitoring_service.py`, `monitoring.py`.
- **Findings:** `AmendmentService` deduplicates by `(tender_id, amendment_number)`, classifies materiality (`critical`/`major`/`minor`), invalidates approvals on critical amendments, and enforces `check_submission_gate()`.
- **Status:** **VERIFIED** (`test_phase11_amendment_monitoring.py`).
