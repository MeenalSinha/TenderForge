# Design — Phase 6: ProofLink 2.0 & Evidence Intelligence

1. **`EvidenceService`**:
   - `revoke_evidence(db, evidence_id, reason)` -> sets `status="revoked"`, calls `invalidate_on_evidence_change`.
   - `supersede_evidence(db, evidence_id, replacement_id, reason)` -> sets `status="superseded"`, calls `invalidate_on_evidence_change`.
   - `verify_evidence_integrity(db, evidence_id)` -> checks linked `Document.checksum_sha256` against stored binary if available, and reports `content_integrity` separately from `source_authenticity`.
2. **`AdvancedProofLinkService`**:
   - `invalidate_on_evidence_change` invalidates affected `ClaimLineage` rows AND downgrades affected `Proposal.status` from `"approved"` to `"draft"` and marks affected `HumanApproval.decision` as `"invalidated"`.
   - `audit_evidence_freshness` reads default `warning_window_days` from config and triggers `invalidate_on_evidence_change` for newly expired evidence.
