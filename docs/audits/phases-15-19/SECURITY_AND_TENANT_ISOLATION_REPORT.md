# Security & Tenant Isolation Report — Phases 15–19

- Every new route in `portfolio.py`, `integrations.py`, `governance.py`, and `operations.py` enforces `authenticate_user`, `require_role`, and `resolve_organization` / `resolve_workspace`.
- Cross-tenant access returns HTTP 404; non-admin access to admin diagnostics returns HTTP 403.
- API keys & webhook secrets are hashed with SHA-256 and never returned in list endpoints.
- SSRF checks block localhost/private IPs on integrations and webhooks.
