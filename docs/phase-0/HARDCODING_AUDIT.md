# Phase 0 — Hardcoding Audit

**Audit scope:** All `.py`, `.ts`, `.tsx`, `.yaml`, `.toml`, `.env.example`, `Dockerfile*`, `docker-compose*.yml` files.
**Audit date:** 2026-03-12
**Auditor:** Phase 0 baseline inspection

---

## Finding classification

| Level | Meaning |
|---|---|
| CRITICAL | Exploitable without prerequisites; must be fixed before any deployment |
| HIGH | Exploitable under realistic conditions; fix before production |
| MEDIUM | Technical debt; fix in Phase 2–3 |
| LOW | Informational; acceptable or cosmetic |
| ACCEPTED_DOMAIN_INVARIANT | Legitimate algorithmic constant with single definition and test coverage |

---

## Findings

### HCA-01 — Default JWT secret in `config.py` (line 45)

| Field | Value |
|---|---|
| **Severity** | CRITICAL |
| **File** | `backend/app/core/config.py:45` |
| **Original value** | `"tenderforge-enterprise-secret-key-change-in-production-2026"` |
| **Current behaviour** | Any deployment that did not set `JWT_SECRET_KEY` in its environment used this known, publicly readable secret for all token signing. Any party reading this repository could forge valid JWTs. |
| **Impact** | Full authentication bypass and privilege escalation on any deployment that did not set an override. |
| **Fix applied (Phase 0)** | Default changed to `"__TENDERFORGE_JWT_SECRET_NOT_SET__"`. In development, `_validate_production_secrets()` auto-derives a cryptographically random ephemeral secret at startup. In production, startup fails with an explicit error if the value is unset or on the blocklist. |
| **Migration needed** | No (config only). Existing sessions on previously deployed instances become invalid when the secret is rotated — expected and correct. |

---

### HCA-02 — Wildcard CORS origin in `.env.example`

| Field | Value |
|---|---|
| **Severity** | HIGH |
| **File** | `.env.example` (top of file) |
| **Original value** | `CORS_ORIGINS=["*"]` |
| **Current behaviour** | Any operator copying `.env.example` verbatim and running with `allow_credentials=True` created a permissive CORS policy that lets any origin read credentialed responses. This also silently bypassed the existing production CORS guard in `config.py`. |
| **Impact** | Cross-origin credential theft; CSRF risk where cookies are used. |
| **Fix applied (Phase 0)** | Replaced with explicit localhost origins for development. Added inline comment explaining the production constraint. |
| **Migration needed** | No. |

---

### HCA-03 — Weak bcrypt rounds default (4 rounds)

| Field | Value |
|---|---|
| **Severity** | HIGH |
| **File** | `backend/app/core/config.py:48` |
| **Original value** | `BCRYPT_ROUNDS: int = 4` with no production guard |
| **Current behaviour** | bcrypt at 4 rounds is acceptable for automated tests but provides negligible protection against offline dictionary attacks if the database is compromised. No guard prevented this value being used in production. |
| **Impact** | Password database breakable in minutes on modern hardware if leaked. |
| **Fix applied (Phase 0)** | Added production startup check: `BCRYPT_ROUNDS >= 12` required when `ENVIRONMENT=production`. Default value unchanged (4) for test speed. |
| **Migration needed** | No schema change. Existing password hashes remain valid; they were created with the rounds active at registration time. New registrations in production will use >= 12 rounds after the operator sets the env var. |

---

### HCA-04 — Silent mock-connector fallback in `ConnectorRegistry`

| Field | Value |
|---|---|
| **Severity** | HIGH |
| **File** | `backend/app/integrations/procurement/connector_registry.py:38-39` |
| **Original value** | `connector_cls = MockSandboxConnector` (silent fallback) |
| **Current behaviour** | Any unrecognised connector type silently executed the mock sandbox connector. An operator configuring a real procurement source (e.g. a government portal) with a typo in the type string would believe they were syncing live data while actually receiving synthetic mock data. |
| **Impact** | Silent data integrity failure; synthetic opportunities could enter the production database undetected. |
| **Fix applied (Phase 0)** | Fallback removed. Unknown types now raise `ValueError` with a clear message listing available types. The sync service wraps connector construction in a try/except that records the error, so the job surfaces as `failed` with a legible message. |
| **Migration needed** | No. Any deployment using an unknown type was already broken (just silently). |

---

### HCA-05 — Mock AI provider default (`AI_PROVIDER=mock`) in production

| Field | Value |
|---|---|
| **Severity** | HIGH |
| **File** | `backend/app/core/config.py` and `.env.example` |
| **Original value** | No production guard on `AI_PROVIDER=mock` |
| **Current behaviour** | An operator deploying with the example env file would run mock AI in production. Tender intelligence results would be synthetic, without any visible indicator that actual AI analysis did not occur. |
| **Impact** | Silent quality failure; fabricated intelligence masquerades as real analysis. Distinct from the `MissingConfigProvider` path, which correctly signals `ai_configuration_required`. |
| **Fix applied (Phase 0)** | Production startup now rejects `AI_PROVIDER=mock` with an explicit error. `.env.example` documents the restriction. `AI_PROVIDER=none` remains valid for production with explicit opt-out. |
| **Migration needed** | No. |

---

### HCA-06 — Machine-specific Python interpreter paths in `pyproject.toml`

| Field | Value |
|---|---|
| **Severity** | MEDIUM |
| **File** | `pyproject.toml` — `[tool.pyrefly].site_package_path` |
| **Original value** | `C:/Users/Meenal Sinha/AppData/Local/Programs/Python/Python314/...` (two entries) |
| **Current behaviour** | Any other developer or CI runner would see pyrefly failing to resolve imports from an absent path, producing false type errors. This is a linter configuration break, not a runtime break. |
| **Impact** | Broken linting for every developer other than the original author; CI type-check failures on any agent that is not this exact machine. |
| **Fix applied (Phase 0)** | `site_package_path` entries removed with explanatory comment; pyrefly resolves site-packages from the active interpreter automatically. |
| **Migration needed** | No. |

---

### HCA-07 — Database port exposed to all interfaces in production Compose

| Field | Value |
|---|---|
| **Severity** | HIGH |
| **File** | `docker-compose.yml:16` |
| **Original value** | `ports: - "5432:5432"` on the `db` service |
| **Current behaviour** | PostgreSQL was bound to `0.0.0.0:5432` on the host, making it reachable from any network interface (and thus from the internet if the host lacked a firewall). |
| **Impact** | Direct database access with only the application credential standing between the attacker and all data. |
| **Fix applied (Phase 0)** | Database port mapping removed. PostgreSQL is now reachable only inside the `tenderforge_net` bridge network by the backend service. |
| **Migration needed** | No. |

---

### HCA-08 — Backend API port exposed to all interfaces in production Compose

| Field | Value |
|---|---|
| **Severity** | MEDIUM |
| **File** | `docker-compose.yml` — `backend.ports` |
| **Original value** | `"8000:8000"` |
| **Current behaviour** | Backend API bound to `0.0.0.0:8000`, bypassing the nginx reverse proxy. External callers could reach the API directly, skipping nginx-enforced headers, rate limiting, and body size controls. |
| **Impact** | Security header and nginx rate-limit bypass for any client that accessed port 8000 directly. |
| **Fix applied (Phase 0)** | Changed to `"127.0.0.1:8000:8000"` so the API is reachable from the host for diagnostics but not from external interfaces. |
| **Migration needed** | No. |

---

### HCA-09 — Hardcoded default workspace/organisation IDs in `config.py`

| Field | Value |
|---|---|
| **Severity** | MEDIUM |
| **File** | `backend/app/core/config.py` and `config/application.yaml` |
| **Values** | `ws-default-0000-0000-000000000000`, `org-default-0000-0000-000000000000` |
| **Current behaviour** | Auto-created when no workspace_id is supplied to `ensure_default_workspace`. Used by `create_test_token()` in `security_auth.py` and throughout service calls that derive from no authentication context. |
| **Impact** | Documents uploaded without authentication end up in a shared default workspace. This is functional for open development use but would cause cross-tenant contamination if the application were exposed without authentication guards. This finding is **linked to HCA-11 (missing auth on routes)**. |
| **Recommended fix** | Enforce authentication on all resource routes (Phase 3). The default workspace creation remains useful for the test harness. |
| **Migration needed** | No new migration; the workspace is created on first use. |

---

### HCA-10 — `admin@tenderforge.local` hardcoded in `create_test_token()`

| Field | Value |
|---|---|
| **Severity** | LOW |
| **File** | `backend/app/core/security_auth.py:84-93` |
| **Original value** | `email: str = "admin@tenderforge.local"`, `user_id: str = "usr-test-admin"` |
| **Current behaviour** | Helper function used only by test code to generate test JWTs. No production path calls this function. |
| **Impact** | Low. The function is test-only and the credentials are non-operational without a matching database record. |
| **Classification** | LOW — acceptable test helper. The function name makes the test-only intent clear. |
| **Action** | Add a docstring comment explicitly marking this as a test helper only. No migration required. |

---

### HCA-11 — Missing authentication on most resource routes

| Field | Value |
|---|---|
| **Severity** | CRITICAL |
| **File** | `backend/app/api/routes/` — 15 of 24 route modules |
| **Current behaviour** | Routes for tenders, documents, evidence, compliance, proposals, prooflink, workflow, switch, financial, risks, deadlines, opportunities, procurement_sources, bid_decision, bid_outcomes, monitoring, market, portfolio, knowledge, analytics have no `require_role` or `get_current_user_claims` dependency. Only `auth.py` and `organizations.py` and routes with explicit role checks enforce authentication. |
| **Impact** | Unauthenticated callers can read all tenders, upload documents, modify proposals, trigger AI analysis, and read all financial data without possessing a valid JWT. This is the most severe security gap in the existing application. |
| **Recommended fix** | Phase 3 — apply `require_role(Role.VIEWER)` or appropriate level as a router-level dependency on all protected modules, and enforce tenant membership check against the authenticated org_id. |
| **Migration needed** | No schema migration; this is a code change. |

---

### HCA-12 — Hardcoded connector type strings in `ProcurementSourcesView.tsx`

| Field | Value |
|---|---|
| **Severity** | LOW |
| **File** | `frontend/src/components/views/ProcurementSourcesView.tsx:25,55` |
| **Values** | `connector_type: 'US Federal API'`, `connector_type: 'UK Cabinet Office API'` |
| **Current behaviour** | Demo display strings shown in the view without real data. These do not match registered connector types on the backend (`manual_import`, `open_contracting`, etc.). |
| **Impact** | Display-only inaccuracy in a demo view. No backend functionality affected. |
| **Recommended fix** | Replace static display entries with API-driven connector list fetched from `/api/v1/procurement-sources`. Address in Phase 2 frontend cleanup. |

---

### HCA-13 — Hardcoded Switch URL in `SettingsView.tsx`

| Field | Value |
|---|---|
| **Severity** | LOW |
| **File** | `frontend/src/components/views/SettingsView.tsx:20` |
| **Value** | `useState('http://localhost:8765')` |
| **Current behaviour** | Default value pre-filled in the UI Switch URL input field. |
| **Impact** | Low — it is a UI default for a development field, clearly not production data. Should be driven from application settings API. |
| **Recommended fix** | Fetch from `/api/v1/settings` or the authenticated user's organisation settings in Phase 3. |

---

## Summary

| Severity | Count | Fixed in Phase 0 | Deferred |
|---|---|---|---|
| CRITICAL | 2 | 1 (HCA-01 JWT secret) | 1 (HCA-11 unauth routes → Phase 3) |
| HIGH | 5 | 5 (HCA-02, 03, 04, 05, 07) | 0 |
| MEDIUM | 2 | 2 (HCA-06, 08) | HCA-09 linked to Phase 3 |
| LOW | 3 | 0 | HCA-10, 12, 13 (Phase 2–3) |

**All immediately exploitable CRITICAL and HIGH hardcoding defects are fixed as of Phase 0.**
