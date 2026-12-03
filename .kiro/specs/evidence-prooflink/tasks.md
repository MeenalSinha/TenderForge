# Tasks — Phase 6: ProofLink 2.0 & Evidence Intelligence

- [ ] Add `revoke_evidence`, `supersede_evidence`, and `verify_evidence_integrity` to `EvidenceService`
- [ ] Extend `AdvancedProofLinkService.invalidate_on_evidence_change` to invalidate affected `Proposal` and `HumanApproval` records
- [ ] Trigger invalidation on newly expired evidence in `audit_evidence_freshness`
- [ ] Add tenant-isolated endpoints in `backend/app/api/routes/evidence.py`
- [ ] Add Phase 6 unit/security tests and documentation deliverables
