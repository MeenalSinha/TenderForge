# Enterprise Identity & Security — Design

## 1. Context
The audit (Phase 0) found: real JWT/bcrypt/session infrastructure exists, but 15 of 24 route modules lack authentication, tenant membership is never resolved at request time, and the RBAC engine has a config kill-switch. This design closes those gaps by strengthening existing modules.

## 2. Authentication flow (target)

```
Request (Authorization: Bearer <token>)
  → CorrelationIdMiddleware
  → SecurityHeadersMiddleware
  → Router-level dependency: authenticate_user
      decode_access_token (signature, expiry, algorithm)
      load UserSession (revoked = False, expires_at > now)  [new check]
      load User record (active, not suspended)
  → Router-level dependency: resolve_tenant
      OrganizationMember lookup (user_id, org_id from claims)
      → 404 if not a member
  → Route-level dependency: require_role(Role.X)
  → Handler (service call, tenant-scoped)
```

## 3. Component changes

### 3.1 `backend/app/core/rbac.py` (strengthen)
- New dependency `authenticate_user` — JWT decode + session + user state, returns a `Principal` (user_id, email, role, org_id, workspace memberships).
- `require_role` uses the resolved principal instead of trusting `rbac_config.enabled` to bypass (remove the kill-switch).
- 404 (not 403) for cross-tenant resource access to avoid existence leaks.

### 3.2 `backend/app/api/routes/*` (15 modules)
- Add router-level `dependencies=[Depends(authenticate_user)]` on all protected modules.
- Public allow-list: `/health*`, `/auth/login`, `/auth/register`, `/auth/reset*`.
- Mutating endpoints get role floors: documents upload → Author; proposal approval → Approver; org management → Admin; reads → Viewer.

### 3.3 `backend/app/services/auth_service.py` (extend)
- Session validation on each request (session must exist and be unexpired).
- Suspension check: user with `status='suspended'` is rejected at authentication.
- Failed-login rate limiting: in-memory sliding window per email+IP, limit from `AUTH_RATE_LIMIT_PER_MINUTE` (configurable).

### 3.4 Tenant guard `backend/app/api/dependencies/tenant.py` (new)
- `resolve_tenant(db, principal, workspace_id|organization_id)` — resolves membership, returns the verified scope or raises NotFound.
- All services that currently take a client `workspace_id` go through this guard.

### 3.5 Invitations (new module)
- `Invitation` model: id, organization_id, email, role, token_digest, invited_by, expires_at, accepted_at, revoked_at. Migration `006_phase3_identity_security`.
- `invitation_service.py`: create (digest = SHA-256 of `secrets.token_urlsafe(32)`), accept (single-use, expiry, revocation), revoke, list.
- Delivery: log/queue the invitation URL in development; email integration is a documented future item (no SMTP credentials in scope).

### 3.6 Audit events (extend `audit_service.py`)
- New `SecurityEvent` record type on the audit service: login, logout, failed_login, password_reset, password_change, role_change, invitation_created, invitation_accepted, permission_denied, session_revoked, account_suspended.
- Each event: actor, org context, target, correlation ID, timestamp, outcome, safe metadata.
- Audit write path is append-only from the API surface (no update/delete endpoints for audit records).

## 4. Data model changes (migration 006, additive only)
- `invitations` table (above).
- `user_sessions`: add `last_seen_at` column (nullable).
- `organization_members`: add `status` column (default 'active') for suspension scoping.
- Indexes: `ix_invitations_org_email`, `ix_user_sessions_token`.

## 5. Testing strategy
- New test file `tests/security/test_tenant_isolation.py` — cross-org document/tender/evidence access returns 404.
- Extend `tests/security/test_security_attacks.py` — IDOR, header spoofing, token replay, role escalation.
- Extend `tests/api/test_auth_api.py` — suspended user, revoked session, expired token, rate limit.
- All tests use dynamically generated identities.

## 6. Rollout and compatibility
- The frontend already sends the Bearer token; no API contract change expected. If any view calls a now-protected endpoint without a token, the 401 handler will route to login (frontend change).
- Migration 006 tested on fresh and pre-existing databases.
- Backward compatibility: `/auth/me` remains the session bootstrap; response shapes unchanged.
