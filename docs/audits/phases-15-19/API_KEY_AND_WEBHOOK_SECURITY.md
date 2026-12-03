# API Key & Webhook Security Audit (Phase 16)

- API keys (`tf_live_*`) are SHA-256 hashed (`key_hash`), shown once, rotated cleanly, and verified via `authenticate_api_key()` with expiry and scope checks (`X-API-Key`).
- Webhooks re-validate destination URLs via `_SSRFValidator.validate_security()` right before HTTP dispatch, sign payloads with `HMAC-SHA256`, enforce replay skew (`max_skew_seconds=300`), and transition failed deliveries to `dead_letter`.
