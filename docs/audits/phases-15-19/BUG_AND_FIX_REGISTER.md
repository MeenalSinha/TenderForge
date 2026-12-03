# Bug & Fix Register — Phases 15–19 Implementation

| Bug ID | Phase | Severity | Description | Root Cause | Fix | Regression Test | Status |
|---|---|---|---|---|---|---|---|
| P16-INT-001 | 16 | MEDIUM | `EnterpriseIntegrationService._validate_url` referenced wrong module path & non-existent static method `validate_external_url` | `BaseProcurementConnector` lives in `backend.app.integrations.procurement.base_connector` and exposes instance method `validate_security` | Updated import and used `_SSRFValidator(...).validate_security(url)` | `test_phase16_integrations_keys_hmac_webhooks_and_csv_import` | FIXED_AND_VERIFIED |
