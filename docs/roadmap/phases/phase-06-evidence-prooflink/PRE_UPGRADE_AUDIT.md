# Phase 6 — Pre-Upgrade Audit & Architecture: ProofLink 2.0

Audited `EvidenceService`, `ProofLinkService`, `AdvancedProofLinkService`, `evidence.py`, and `prooflink.py`:
- **Preserved:** SHA-256 `ClaimLineage` hashing, `EvidenceContradiction` detection, and `audit_evidence_freshness`.
- **Added:** `revoke_evidence()`, `supersede_evidence()`, `verify_evidence_integrity()` (distinguishing SHA-256 content integrity from issuer authenticity), downstream `Proposal`/`HumanApproval` invalidation propagation, and expiry-triggered invalidation.
