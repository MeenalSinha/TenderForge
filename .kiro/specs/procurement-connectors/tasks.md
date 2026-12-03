# Tasks — Phase 5: Procurement Connector & Data Intelligence 2.0

- [ ] Harden `BaseProcurementConnector.validate_security` with DNS resolution, port, and redirect checks
- [ ] Isolate `mock_sandbox` from production in `ConnectorRegistry`
- [ ] Add retry/backoff, 429 handling, redirect validation, and response-size limits to `OpenTenderApiConnector`
- [ ] Add discrepancy recording and `get_source_health()` in `OpportunityService` + route in `procurement_sources.py`
- [ ] Remove static demo sources from `ProcurementSourcesView.tsx` (TD-23)
- [ ] Add Phase 5 unit/security tests and documentation deliverables
