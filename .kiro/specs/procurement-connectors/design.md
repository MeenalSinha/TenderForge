# Design — Phase 5: Procurement Connector & Data Intelligence 2.0

1. **`BaseProcurementConnector.validate_security()`**:
   - Validates scheme (`https` required unless `allow_insecure_http`), allowed ports (`80`, `443`, or configured), hostname blocklist, IP literal check, and `socket.getaddrinfo()` DNS resolution check against private/loopback/link-local/reserved IPs.
2. **`ConnectorRegistry.get_connector()`**:
   - Blocks `mock_sandbox` when `settings.ENVIRONMENT.lower() == "production"`.
3. **`OpenTenderApiConnector`**:
   - Uses `httpx.AsyncClient(follow_redirects=False)` and validates any `3xx` `Location` header via `validate_security()` before following (bounded max redirects).
   - Enforces `max_response_bytes` and bounded retry with backoff on 429/5xx.
4. **`OpportunityService`**:
   - Detects conflicting `submission_deadline`, `estimated_budget`, and `buyer_name` on duplicate `deduplication_hash` matches and records `discrepancies` in `raw_payload`.
   - Adds `get_source_health(db, source_id)` aggregating `ConnectorRun` records.
5. **Frontend `ProcurementSourcesView.tsx`**:
   - Removes hardcoded `defaultSources` and fake `setTimeout` sync (TD-23).
