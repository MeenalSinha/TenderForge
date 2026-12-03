# Phase 5 — Deduplication, Discrepancy Reconciliation & Monitoring

- `OpportunityService.sync_source()` compares incoming `submission_deadline`, `estimated_budget`, and `buyer_name` against existing `SourceOpportunity` records sharing the same `deduplication_hash` and records conflicts in `raw_payload["discrepancies"]` instead of silently overwriting.
- `OpportunityService.get_source_health()` and `GET /api/v1/procurement-sources/{source_id}/health` aggregate persisted `ConnectorRun` telemetry.
- `ProcurementSourcesView.tsx` no longer renders static demo connectors (TD-23 resolved).
