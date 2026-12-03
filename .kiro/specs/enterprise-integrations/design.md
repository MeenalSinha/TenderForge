# Design — Phase 16: Enterprise Integrations

- `EnterpriseIntegrationService` (`backend/app/services/enterprise_integration_service.py`) reuses SSRF validator `validate_external_url` from `backend/app/connectors/base_connector.py` (or `ipaddress` checks) so all configured endpoint URLs and webhook target URLs reject private/loopback/link-local addresses.
- `IntegrationApiKey` generates `tf_live_<token>`, stores `sha256(token)` in `key_hash`, and returns the plaintext token ONCE on creation/rotation.
- `WebhookSubscription` + `WebhookDelivery` sign payloads with `HMAC-SHA256(secret, f"{timestamp}.{payload_json}")` and support `verify_webhook_signature(..., max_skew_seconds=300)` for replay protection.
- `integrations.py` routes enforce `authenticate_user`, `require_role`, and `tenant.py` resolvers.
