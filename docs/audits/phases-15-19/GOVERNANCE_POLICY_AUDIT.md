# Governance Policy Audit (Phase 17)

Audited `GovernanceService.upsert_policy()`: validates non-empty rules dict, `min_approvers >= 1`, `retention_days >= 1`, supersedes prior active version, and logs a hash-chained `GovernanceAuditEvent`.
