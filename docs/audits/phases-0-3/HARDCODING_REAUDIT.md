# TenderForge — Hardcoding Re-Audit

**Verified:** 2026-12-03  
**Scope:** All previously reported HCA findings re-verified against actual source; new findings documented.

---

## Previously Reported Findings — Verification Status

### HCA-01 — JWT secret shipped as code default
**Claim:** Ephemeral dev secret + production guard.  
**Verification:** `backend/app/core/config.py` lines 128–147.

```python
# Development: generates an ephemeral per-process secret
if is_dev and self.JWT_SECRET_KEY == "__TENDERFORGE_JWT_SECRET_NOT_SET__":
    self.JWT_SECRET_KEY = "dev-only-" + secrets.token_urlsafe(48)

# Production: refuses known-weak values and enforces minimum 32 chars
if self.ENVIRONMENT.lower() == "production":
    if not self.JWT_SECRET_KEY or self.JWT_SECRET_KEY in insecure_defaults or len(...) < 32:
        raise ValueError("CRITICAL PRODUCTION SECURITY ERROR ...")
```

**Status: VERIFIED**

---

### HCA-02 — Wildcard CORS in .env.example
**Claim:** Explicit origin list; wildcard rejected in production.  
**Verification:** `config.py` line 143 `if "*" in self.CORS_ORIGINS: raise ValueError(...)`. `.env.example` contains only explicit localhost origins.  
**Status: VERIFIED**

---

### HCA-03 — Bcrypt rounds unchecked in production
**Claim:** `BCRYPT_ROUNDS >= 12` enforced at production startup.  
**Verification:** `config.py` line 147 `if self.BCRYPT_ROUNDS < 12: raise ValueError(...)`. Default in `.env.example` is 4 (development) with explicit comment that production requires ≥12.  
**Status: VERIFIED**

---

### HCA-04 — Silent mock-connector fallback
**Claim:** `connector_registry.py` raises on unknown connector types.  
**Verification:** `backend/app/integrations/procurement/connector_registry.py` raises `ValueError` for unknown connector type strings. Covered by `test_connector_registry` in `test_procurement_connectors.py`.  
**Status: VERIFIED**

---

### HCA-05 — Mock AI provider default in production
**Claim:** `AI_PROVIDER=mock` rejected at production startup.  
**Verification:** `config.py` lines 148–153. The check `if ai_provider in ("mock",): raise ValueError(...)` runs only when `ENVIRONMENT == "production"`. `.env.example` defaults `AI_PROVIDER=mock` with an explicit comment that this is development-only.  
**Status: VERIFIED**

---

### HCA-06 — Machine-specific Python path in pyproject.toml
**Claim:** Removed.  
**Verification:** `pyproject.toml` contains no absolute paths or machine-specific entries.  
**Status: VERIFIED**

---

### HCA-07 — PostgreSQL port exposed to all interfaces
**Claim:** Database service has no published ports.  
**Verification:** `docker-compose.yml` db service has no `ports:` key — the database is accessible only via the internal `tenderforge_net` bridge network.  
**Status: VERIFIED**

---

### HCA-08 — Backend port exposed to all interfaces
**Claim:** Backend bound to `127.0.0.1:8000`.  
**Verification:** `docker-compose.yml` backend service: `ports: - "127.0.0.1:8000:8000"`.  
**Status: VERIFIED**

---

## New Findings This Audit

### NEW-05 — Docker Compose hardcoded environment values
**Finding:** `docker-compose.yml` contained literal values for `JWT_ACCESS_TOKEN_EXPIRE_MINUTES: 1440`, `BCRYPT_ROUNDS: 12`, `STORAGE_PROVIDER: local`, and `LOG_LEVEL: INFO`. Setting these in `.env` had no effect on running containers. Additionally, `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL_NAME`, `AI_API_BASE_URL`, and `CORS_ORIGINS` were entirely absent from the backend environment block, meaning containers used config defaults regardless of operator intent.

**Fix:** All values replaced with `${VAR:-default}` expressions. Missing AI and CORS variables added.  
**Status: FIXED**

---

## Application Configuration — Full Scan

### config/application.yaml
Contains:
- `default_id: "ws-default-0000-0000-000000000000"` — workspace default ID
- `default_organization_id: "org-default-0000-0000-000000000000"` — org default ID

These are development scaffolding identifiers, not production credentials. They are used as a fallback when a user registers without specifying an organisation. The risk (TD-22) is that in a production deployment these could auto-create phantom default organisations. Tracked in technical debt; not a secret leak.

### config/agents/*.yaml
Agent configs contain model names (`gpt-4o`, `claude-3-5-sonnet-20241022`) and temperature/token settings. These are operational defaults, not secrets — the actual API keys come from `AI_API_KEY` environment variable. All within policy.

### config/prompts/
System prompt templates contain only instructional text and `{placeholder}` variables. No secrets, no hardcoded URLs, no tenant data. Prompt injection risk is a separate concern (DR-02) addressed by the AI infrastructure layer.

### .env.example
- No secrets with actual values
- `JWT_SECRET_KEY=` (empty — correct, with generation instruction comment)
- `POSTGRES_PASSWORD=replace_with_strong_password_in_production` (placeholder, not a usable credential)
- `AI_API_KEY=` (empty)
- Production startup guards prevent these defaults from running

### backend/requirements.txt, backend/requirements-dev.txt
No secrets. Dependency versions use `>=` ranges — not locked. Tracked as TD-19.

### frontend/src/
No hardcoded API keys, tokens, or credentials found. Auth token stored in `localStorage` under key `tenderforge_access_token`. Storage location is documented as a known trade-off (HttpOnly cookies would require CSRF handling — deferred to Phase 4).

### tests/
Test fixtures use `uuid4()` for all IDs. No production user IDs, emails, or organisation IDs embedded. `create_test_token()` in `security_auth.py` uses `usr-test-admin` and `admin@tenderforge.local` — synthetic, not real credentials.

---

## Summary

| Finding | Category | Status |
|---------|----------|--------|
| HCA-01 JWT secret | Security | VERIFIED fixed |
| HCA-02 Wildcard CORS | Security | VERIFIED fixed |
| HCA-03 Bcrypt rounds | Security | VERIFIED fixed |
| HCA-04 Connector fallback | Security | VERIFIED fixed |
| HCA-05 Mock AI production | Security | VERIFIED fixed |
| HCA-06 Machine paths | Infrastructure | VERIFIED fixed |
| HCA-07 DB port exposed | Infrastructure | VERIFIED fixed |
| HCA-08 Backend port exposed | Infrastructure | VERIFIED fixed |
| NEW-05 Docker Compose hardcoded values | Infrastructure | FIXED this audit |
| Default org/workspace IDs in application.yaml | Configuration | OPEN (TD-22, low risk) |
| Token in localStorage | Security | OPEN (Phase 4) |
