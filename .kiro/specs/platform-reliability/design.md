# Design — Phase 18: Platform Reliability

- `OperationsService` (`backend/app/services/operations_service.py`) provides:
  - `TenantTTLCache` keyed strictly by `(organization_id, namespace, key)` with TTL expiry and `invalidate_org(organization_id)`.
  - `get_operational_summary(db, organization_id)` aggregating `ProcessingJob`, `ConnectorRun`, `WebhookDelivery`, and `BackupVerificationRecord` counts (admin-only via `/api/v1/operations/summary`).
  - `create_and_verify_backup(db, organization_id, source_dir, user_id)` creating a SHA-256 checksummed archive, extracting into an isolated `TemporaryDirectory`, verifying every file hash, and recording `BackupVerificationRecord`.
