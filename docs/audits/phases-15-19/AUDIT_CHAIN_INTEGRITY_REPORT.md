# Audit Chain Integrity Report (Phase 17)

`GovernanceAuditEvent` links `prev_event_hash` -> `event_hash` using canonical SHA-256 including `correlation_id`. `verify_audit_chain()` detects payload tampering and link breaks. Note: SHA-256 chaining is tamper-evident, not equivalent to external WORM immutability against a privileged DB admin.
