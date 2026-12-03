# Phase 5 — Pre-Upgrade Audit: Procurement Connectors

Audited `BaseProcurementConnector`, `ConnectorRegistry`, `OpenTenderApiConnector`, `ManualImportConnector`, `MockSandboxConnector`, `OpportunityService`, and `ProcurementSourcesView.tsx`:
- **Gaps:** No DNS resolution SSRF check, no redirect target validation, no 429/5xx backoff or response-size limit in `OpenTenderApiConnector`, `mock_sandbox` not blocked in production, duplicate syncs overwrote fields without recording discrepancies, no `/health` endpoint on sources, and `ProcurementSourcesView.tsx` had hardcoded demo sources (TD-23).
