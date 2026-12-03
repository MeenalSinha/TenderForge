# Phase 5 — Security, SSRF, and Connector Architecture

- **SSRF Hardening (`base_connector.py`, `open_tender_connector.py`)**:
  - Enforces HTTPS (unless `allow_insecure_http`), allowed ports `[80, 443]`, blocked hostnames, private/loopback/link-local/reserved/unspecified IP rejection, `socket.getaddrinfo()` DNS resolution validation, manual redirect validation (`follow_redirects=False`), and `max_response_bytes` ceiling.
- **Production Isolation (`connector_registry.py`)**:
  - `mock_sandbox` raises `ValueError` when `ENVIRONMENT=production`.
- **Reliability**: Bounded retries with exponential backoff and `Retry-After` support on HTTP 429/5xx.
