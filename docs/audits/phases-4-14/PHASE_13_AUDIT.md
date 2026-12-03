# Phase 13 Audit — Bid Finalization & Controlled Handover

- **Scope:** `bid_readiness_service.py`, `export_service.py`, `bid_finalization.py`, `BidReadinessView.tsx`.
- **Findings:** See `docs/audits/phases-13-14/PHASE_13_AUDIT.md` and `BUG_FIX_REGISTER.md` (`AUD-13-001`..`008`). Plus `AUD-12-001` added `HumanTask.organization_id == ws.organization_id` guard in `BidReadinessService`.
- **Status:** **FIXED_AND_VERIFIED** (live browser E2E **BLOCKED**).
