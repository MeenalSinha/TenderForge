# TenderForge — Phase 3 Identity & Security Audit

**Verified:** 2026-12-03

---

## 1. Authentication Lifecycle

### Registration → Login → JWT → Session → Revocation chain

Traced through `AuthService`:

| Step | Implementation | Status |
|------|---------------|--------|
| Registration | `register_user` — bcrypt hash, org/membership creation, JWT | ✅ VERIFIED |
| Password hashing | `hash_password` — bcrypt with `settings.BCRYPT_ROUNDS` | ✅ VERIFIED |
| Login | `authenticate_user` — rate check, credential verify, session persist | ✅ VERIFIED |
| JWT creation | `create_access_token` — HS256, expiry from settings | ✅ VERIFIED |
| Session persistence | `UserSession` row with `token_hash`, `expires_at` | ✅ VERIFIED |
| Request authentication | `authenticate_user` dependency — JWT decode + session check + membership | ✅ VERIFIED |
| Session revocation | `logout_user` — `is_revoked = True` on session row | ✅ VERIFIED |
| Password reset | Single-use token, SHA-256 digest stored, 1h expiry | ✅ VERIFIED |
| Session invalidation on reset | All active sessions revoked on `reset_password` | ✅ FIXED this audit |

---

## 2. Password Reset Security

### Finding (P0 — CRITICAL)
`POST /auth/forgot-password` returned the plaintext reset token in `data.reset_token` unconditionally. Any API client, proxy log, or browser DevTools network tab would capture live reset tokens.

### Fix applied
```python
include_token = settings.ENVIRONMENT.lower() in ("development", "dev", "local", "test", "testing")
data=ForgotPasswordResponse(
    message="Password reset instructions dispatched.",
    reset_token=token if include_token else None,
)
```

### Tests verifying the fix
- `test_forgot_password_production_does_not_expose_token` — asserts `reset_token is None` in production
- `test_forgot_password_nonexistent_email_returns_generic_message` — asserts no account enumeration
- `test_forgot_password_development_exposes_token` — asserts dev behaviour preserved

### Session invalidation on reset
`reset_password` now revokes all active sessions for the user before committing:
```python
active_sessions = db.execute(select(UserSession).where(
    UserSession.user_id == user.id,
    UserSession.is_revoked.is_(False),
)).scalars().all()
for session in active_sessions:
    session.is_revoked = True
```
Test: `test_password_reset_invalidates_all_sessions` — creates 2 sessions, resets password, asserts both revoked.

---

## 3. Organisation Membership Suspension

### Finding (P0 — CRITICAL)
Migration 006 added `organization_members.status VARCHAR(32) DEFAULT 'active'`. The ORM model had no `status` column. `authenticate_user`, `resolve_organization`, and `resolve_workspace` never read it. Suspension had zero effect.

### Fix applied

**models.py:**
```python
status = Column(String(32), default="active", nullable=False)  # active, suspended
```

**rbac.py `authenticate_user`:**
```python
if getattr(membership, "status", "active") != "active":
    raise HTTPException(401, "Organisation membership is suspended.")
```

**tenant.py `resolve_organization` and `resolve_workspace`:**
```python
if member.status != "active":
    raise HTTPException(404, "Organization not found or access denied.")
```

404 (not 403) prevents confirming the resource exists to suspended users.

### Tests
- `test_suspended_member_cannot_authenticate` — suspends membership, asserts 401
- `test_active_member_can_authenticate` — confirms active membership passes

---

## 4. Revoked Session Enforcement

`authenticate_user` checks:
```python
session = db.query(UserSession).filter(
    UserSession.user_id == user_id,
    UserSession.token_hash == token_hash,
    UserSession.is_revoked == False,
    UserSession.expires_at > now,
).first()
if not session:
    raise HTTPException(401, "Invalid or expired session.")
```

Test: `test_revoked_session_cannot_authenticate` — revokes session, asserts 401 on subsequent request.

---

## 5. Route Protection (default-deny)

### Finding (P1 — HIGH)
8 of 25 route modules had no authentication. The consolidated Phase 3 report claimed 24/24 protected. The claim was false.

### Fix applied
All 8 modules now wire `authenticate_user` or `require_role` to every endpoint:

| Module | Endpoints fixed | Minimum role |
|--------|----------------|-------------|
| `documents.py` | 5 | Author (upload), Viewer (reads) |
| `evidence.py` | 5 | Author (write), Viewer (reads) |
| `compliance.py` | 2 | Reviewer (evaluate), Viewer (read) |
| `prooflink.py` | 3 | Reviewer (confirm), Author (match), Viewer (list) |
| `proposals.py` | 6 | **Approver (approve/export)**, Reviewer (audit), Author (draft), Viewer (read) |
| `tenders.py` | 5 | Author (create/analyse), Viewer (reads) |
| `switch.py` | 6 | Author (execute), Viewer (status/list) |
| `workflow.py` | 2 | Reviewer (step), Viewer (state) |

**Verification:** 24/25 route modules protected. `health.py` intentionally public. 125/125 tests pass.

---

## 6. RBAC Kill-Switch

Confirmed removed. `rbac.py` contains no `if not settings.rbac_config.get("enabled", True)` bypass. The role hierarchy is always enforced.

Role hierarchy verified:
```
Viewer(1) < Author(2) < Reviewer(3) < Approver(4) < Admin(5)
```

---

## 7. JWT Principal Trust

`get_current_user_claims` extracts `org_id` from the JWT claim. `authenticate_user` then verifies the user is an active member of that org in the database — the JWT claim alone does not grant access. If the JWT contains an `org_id` the user is not a member of (e.g. a tampered token), the membership query returns `None` and the request is rejected with HTTP 401.

The `create_test_token` helper (dev/test only) uses `settings.default_organization_id` as the default org. This is a development convenience and cannot create production access — production membership is always validated against the database.

---

## 8. Invitation System

| Property | Implementation | Test |
|----------|---------------|------|
| Token generation | `secrets.token_urlsafe(32)` | ✅ |
| Storage | SHA-256 digest only | ✅ `test_create_invitation_success` asserts `token_digest != token` |
| Single-use | `accepted_at` set on accept; re-accept raises 400 | ✅ `test_accept_invitation_already_accepted` |
| Expiry | `expires_at` checked on accept | ✅ `test_accept_invitation_expired` |
| Email matching | Invitee email compared to invitation email | ✅ `test_accept_invitation_email_mismatch` |
| Revocation | `revoked_at` set by admin | ✅ `test_revoke_invitation_success` |
| Duplicate prevention | Active invitation check before creating new | ✅ `test_create_invitation_duplicate_active` |

Invitation tokens are not returned in the route response (the route layer delegates to the service, which returns the plaintext token for delivery through a configured channel). **Note:** No email delivery is configured — this is a known gap. In production, the token must be delivered through a verified channel before the invitation system is used.

---

## 9. Rate Limiting

The in-memory sliding window (`_login_attempts` dict in `auth_service.py`) works correctly within a single process. With 4 Uvicorn workers in production, each worker maintains an independent dict, giving an effective limit of `AUTH_RATE_LIMIT_PER_MINUTE × workers`. Documented as NEW-04 in the technical debt register.

---

## 10. Outstanding Risks

| Risk | Severity | Status |
|------|----------|--------|
| Resource-level IDOR (documents, proposals, evidence) | MEDIUM | OPEN — NEW-08 |
| Rate limiter not shared across workers | MEDIUM | OPEN — NEW-04 |
| No email delivery for password reset or invitations | MEDIUM | OPEN — Phase 4 |
| Token stored in localStorage (XSS exposure) | MEDIUM | OPEN — Phase 4 |
| No refresh token / token deny-list | LOW | OPEN — Phase 4 |
