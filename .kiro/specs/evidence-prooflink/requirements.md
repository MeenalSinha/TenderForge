# Requirements — Phase 6: ProofLink 2.0 & Evidence Intelligence

- **REQ-6.1**: Support evidence lifecycle transitions (`valid`, `expired`, `expiring_soon`, `revoked`, `superseded`) with organisation isolation.
- **REQ-6.2**: Explicitly distinguish content integrity (SHA-256 hash verification) from source authenticity (`verify_evidence_integrity`).
- **REQ-6.3**: Propagate evidence modification, expiry, revocation, and supersession to `ClaimLineage` and affected `Proposal` / `HumanApproval` records.
- **REQ-6.4**: Support configurable freshness warning windows and contradiction detection without auto-deleting conflicting evidence.
