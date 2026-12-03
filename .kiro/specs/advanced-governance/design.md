# Design — Phase 17: Advanced Governance

- `GovernanceService` (`backend/app/services/governance_service.py`) manages:
  - `upsert_policy()` (supersedes previous active policy version with `version_number + 1` and logs a hash-chained `GovernanceAuditEvent`).
  - `enforce_segregation_of_duties(actor_user_id, creator_user_id)` raising `SecurityError` on self-approval.
  - `create_delegation()` / `revoke_delegation()` enforcing `expires_at > starts_at` and non-self delegation.
  - `record_audit_event()` / `verify_audit_chain()` computing canonical SHA-256 over `(prev_event_hash, organization_id, actor_user_id, action, resource_type, resource_id, before_values, after_values, reason)` so any silent tampering breaks the chain!
  - `place_legal_hold()` / `release_legal_hold()` / `assert_not_under_legal_hold()`.
  - `map_compliance_control()` validating `control_layer in ("technical_control", "org_policy", "uploaded_evidence", "human_attestation")`.
