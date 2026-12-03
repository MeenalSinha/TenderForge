# Phase 13 Readiness Engine Audit

Inspected `backend/app/services/bid_readiness_service.py` (`POLICY_VERSION = "1.1.0"`).
- **Eligibility:** Now fails closed (`BLOCKED`) when `BidEvaluation` is missing or `eligibility_gates_passed` is `False`.
- **Documents:** Distinguishes missing documents when tender requires documents (`BLOCKED`) vs none required (`warnings`).
- **Evidence:** Blocks on missing/dangling `evidence_id`, cross-org evidence, `revoked`/`expired`/`pending_verification` status, or `expiry_date < utcnow`.
- **Approvals:** Binds `HumanApproval` to current `ProposalRevision` timestamp and checks authorized roles (`Approver`, `Admin`).
- **Financial:** Blocks when `tender.estimated_value` or metadata requires a financial proposal and none exists, or when `Decimal` line-item sum / currency / validation fails.
