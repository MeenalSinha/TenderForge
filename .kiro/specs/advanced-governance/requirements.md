# Requirements — Phase 17: Advanced Enterprise Governance, Compliance & Audit Management

1. Versioned, attributable organization governance policies (approval thresholds, segregation-of-duties rules, retention days, freshness limits).
2. Segregation-of-duties enforcement blocking self-approval of restricted actions and time-bounded/scope-bounded role delegations.
3. Tamper-evident `GovernanceAuditEvent` SHA-256 hash chain (`prev_event_hash` -> `event_hash`) with independent chain verification (`verify_audit_chain`).
4. Legal holds (`LegalHold`) that block retention/deletion operations on protected resources until explicitly released.
5. Compliance control mapping clearly separating `technical_control`, `org_policy`, `uploaded_evidence`, and `human_attestation` without fabricating certifications.
6. Tenant-isolated REST API and `GovernanceAdminView.tsx`.
