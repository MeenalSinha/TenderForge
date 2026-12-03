# Operations & Cache Audit (Phase 18)

- Fixed `get_operational_summary()` (`AUD-18-001`) so `ProcessingJob` and `ConnectorRun` failure counts are strictly joined and filtered by `organization_id`.
- `TenantTTLCache` isolates keys by `(organization_id, namespace, key)` with TTL expiry and `invalidate_org()`; documented as process-local (Redis-backed shared cache recommended for multi-worker deployments).
