# Requirements — Phase 5: Procurement Connector & Data Intelligence 2.0

- **REQ-5.1**: Enforce SSRF protection including DNS resolution checks, private/loopback/link-local IP rejection, port restrictions, redirect target validation, and response-size limits.
- **REQ-5.2**: Isolate `MockSandboxConnector` so it cannot be instantiated in `ENVIRONMENT=production`.
- **REQ-5.3**: Support bounded retries, exponential backoff, rate-limit handling (HTTP 429), and pagination in `OpenTenderApiConnector`.
- **REQ-5.4**: Record cross-source discrepancies (deadline, budget, buyer) explicitly on `SourceOpportunity` without silently overwriting verified source fields.
- **REQ-5.5**: Provide persisted connector health/monitoring metrics from `ConnectorRun` and remove static demo sources from `ProcurementSourcesView.tsx` (TD-23).
