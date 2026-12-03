# Tasks — Phase 16: Enterprise Integrations

- [ ] Add `EnterpriseIntegration`, `IntegrationApiKey`, `WebhookSubscription`, `WebhookDelivery` models & migration `010`.
- [ ] Implement `EnterpriseIntegrationService` with SSRF checks, API key hashing/rotation, HMAC webhook signing/replay protection, and CSV/JSON import validation.
- [ ] Add tenant-isolated `integrations.py` routes and register in `routes/__init__.py` and `main.py`.
- [ ] Create `EnterpriseIntegrationsView.tsx` and wire into `Sidebar.tsx` & `App.tsx`.
- [ ] Add `tests/unit/test_phase16_enterprise_integrations.py` and verify.
