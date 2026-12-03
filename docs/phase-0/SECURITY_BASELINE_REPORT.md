# Phase 0 — Security Baseline Report

**Date:** 2026-03-12
**Method:** Source inspection of authentication, authorization, input handling, storage, and integration code, plus the existing security test suite.

## 1. Authentication

| Control | Status | Evidence |
|---|---|---|
| Password hashing | OK | bcrypt, configurable rounds (`security_auth.py:hash_password`) |
| JWT signing/validation | OK (after fix) | PyJWT HS256; production secret guard added Phase 0 (HCA-01) |
| Login flow | OK | `auth_service.authenticate_user` — generic error for unknown user or wrong password (no user enumeration in the response; see note below) |
| Password reset | OK | single-use SHA-256-hashed token, 1-hour expiry, is_used flag |
| Session records | PARTIAL | `UserSession` model exists; revocation enforced on logout. No expiry sweep job. |
| Token revocation | PARTIAL | Logout deletes session; no deny-list for access tokens (24 h lifetime means a stolen token is valid up to a day) |

Note: `auth_service.request_password_reset` logs "non-existent email" — the response body is uniform, but the log line leaks existence to operators. Acceptable; flagged LOW.

## 2. Authorization

| Control | Status | Evidence |
|---|---|---|
| JWT-based identity | OK | `rbac.get_current_user_claims` decodes the Bearer token; client `X-User-Role` headers are not trusted |
| Role hierarchy | OK | Viewer < Author < Reviewer < Approver < Admin with permission sets |
| Route enforcement | **FAIL** | 15 of 24 route modules have no auth dependency (HCA-11) — the dominant finding |
| Role-config kill-switch | RISK | `rbac.require_role` returns `"Admin"` when `settings.rbac_config.enabled` is false. This is a test convenience but is itself a config-driven security bypass; must be removed in Phase 3 |
| Frontend permission gating | PARTIAL | Navigation hides admin views by role, but this is cosmetic (not security) |

## 3. Tenant isolation

| Control | Status |
|---|---|
| Org-scoped queries | OK for evidence, market, knowledge, opportunities, bid outcomes (verified `organization_id ==` filters) |
| Workspace-scoped queries | OK for documents, tenders (verified `workspace_id` filters) |
| Membership resolution on writes | **FAIL** — `documents`/`tenders`/`evidence` accept client-supplied `workspace_id` with no check that the caller belongs to the workspace's organisation |
| Background jobs | N/A — no async job runner exists yet |
| Object storage | Local provider, single `./storage` root; no per-tenant prefix. Acceptable for single-tenant dev; must be scoped in Phase 3 |

## 4. Input and file handling

| Control | Status | Evidence |
|---|---|---|
| Filename sanitisation | OK | `security.sanitize_filename` strips path separators, null bytes, traversal |
| Extension allow-list | OK | From `document_processing.yaml` via settings |
| Magic byte verification | OK | `verify_file_signature` for PDF/DOCX/XLSX |
| Size limit | OK | `MAX_UPLOAD_SIZE_BYTES` (50 MB) enforced pre-read... note: the whole body is read into memory first; a stream-based check is a Phase 2 improvement |
| SQL injection | OK | ORM parameterised queries throughout; no raw string interpolation observed |
| Path traversal | OK | Filenames sanitised; storage paths built from server-side IDs |
| SSRF | OK | `base_connector` blocks private ranges, loopback, insecure HTTP; tested by `test_ssrf_protection_blocks_internal_ips` |

## 5. CORS / headers / errors

| Control | Status |
|---|---|
| CORS | Explicit origin list; wildcard rejected in production (guard added Phase 0); `.env.example` fixed |
| Security headers | OK — nosniff, DENY framing, referrer policy, permissions policy via middleware |
| Error disclosure | OK — domain exceptions return codes; the generic 500 handler returns no internals |
| Correlation IDs | OK — generated per request, echoed in response header and envelope |

## 6. Threat register

| ID | Threat | Vector | Likelihood | Impact | Status |
|---|---|---|---|---|---|
| T-01 | Unauthenticated data access | Direct API calls to resource routes | High | Critical | Open — Phase 3 |
| T-02 | Cross-tenant document access | Arbitrary `workspace_id` parameter | High | Critical | Open — Phase 3 |
| T-03 | Forged JWTs via known secret | Deployment without env override | Medium | Critical | **Fixed Phase 0** |
| T-04 | Credential brute force | No rate limiter on login (constant configured, not enforced) | Medium | High | Open — Phase 3 |
| T-05 | Synthetic data contamination | Mock connector fallback / mock AI in production | Medium | High | **Fixed Phase 0** |
| T-06 | Database exposure | Published 5432 port | Medium | Critical | **Fixed Phase 0** |
| T-07 | API bypass of ingress | Published 8000 on all interfaces | Medium | Medium | **Fixed Phase 0** |
| T-08 | RBAC kill-switch via YAML | `rbac.enabled: false` disables all checks | Low | Critical | Open — Phase 3 |
| T-09 | Stolen access token (24 h lifetime) | No refresh rotation / deny-list | Medium | High | Open — Phase 3 |
| T-10 | Weak password hashing in production | BCRYPT_ROUNDS default 4 | Medium | High | **Fixed Phase 0** (startup guard) |

## 7. Existing security tests

`tests/security/` contains `test_security_attacks.py` and `test_auth_audit.py` — both passing (part of the 101-test suite). They cover password hashing, token handling, audit logging of auth events. They do **not** cover cross-tenant access — Phase 3 must add that.
