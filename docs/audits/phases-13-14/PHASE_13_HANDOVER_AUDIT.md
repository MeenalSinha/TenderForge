# Phase 13 Handover & Revocation Audit

Inspected `ExportService.record_handover()`, `ExportService.revoke_package()`, and `bid_finalization.py` routes.
- `download_bid_package` blocks `REVOKED` and `SUPERSEDED` packages, validates storage path containment, and runs `verify_package()` before serving `FileResponse`.
- `record_handover()` blocks `REVOKED`, `SUPERSEDED`, and duplicate `HANDED_OVER` statuses, verifies package integrity prior to handover, and explicitly notes external buyer submission remains a manual human action outside TenderForge.
- `revoke_package()` requires a reason (`min_length=5`) and rejects duplicate revocation.
