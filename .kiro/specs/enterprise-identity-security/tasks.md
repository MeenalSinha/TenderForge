# Enterprise Identity & Security — Tasks

Status: `[x]` complete, `[~]` in progress, `[ ]` not started, `[!]` blocked.

## T-01 Authentication hardening
- [ ] Add `authenticate_user` dependency (JWT + session + user state) in `rbac.py`
- [ ] Enforce session validity and user suspension on every protected request
- [ ] Remove the `rbac.enabled` kill-switch bypass
- [ ] Tests: expired/revoked/malformed token, suspended user, logout invalidation

## T-02 Default-deny route protection
- [ ] Apply `authenticate_user` to all 15 unprotected route modules
- [ ] Define the public allow-list (health, auth login/register/reset)
- [ ] Apply role floors to mutating endpoints (upload=Author, approve=Approver, org admin=Admin)
- [ ] Tests: 401 without token on every resource endpoint; 403 for role violations

## T-03 Tenant membership resolution
- [ ] Implement `backend/app/api/dependencies/tenant.py` guard
- [ ] Route all `workspace_id`/`organization_id` inputs through the guard
- [ ] Return 404 for cross-tenant access
- [ ] Tests: cross-org, cross-workspace, cross-user session ID — all 404

## T-04 Rate limiting
- [ ] Implement login rate limiting (sliding window per email+IP)
- [ ] Configure limit from `AUTH_RATE_LIMIT_PER_MINUTE`
- [ ] Tests: locked after N attempts, unlock window

## T-05 Invitations
- [ ] Create `Invitation` model + migration 006 (additive)
- [ ] Implement invitation service (digest tokens, single-use, expiry, revocation)
- [ ] Add invitation API endpoints (create, accept, revoke, list)
- [ ] Tests: duplicate, expired, revoked, replayed invitation acceptance

## T-06 Audit events
- [ ] Extend audit service with security-event types
- [ ] Emit events for login, logout, failed login, role change, invitation, permission denial
- [ ] Verify no sensitive values in event payloads
- [ ] Tests: events present after each security operation

## T-07 Database migration 006
- [ ] Inspect existing `004_phase4_auth_models` schema
- [ ] Write migration (invitations, member status, session last_seen, indexes)
- [ ] Test on fresh DB and DB at 005
- [ ] Verify rollback path

## T-08 Frontend security integration
- [ ] Handle 401 globally → route to login
- [ ] Permission-aware navigation from `/auth/me` role
- [ ] Invitation acceptance flow
- [ ] Remove hardcoded Switch URL default (use org settings)

## T-09 Verification
- [ ] Full suite green (>= 101 existing + new security tests)
- [ ] IDOR and privilege-escalation tests passing
- [ ] Write `docs/phase-3/*` deliverables and completion report
- [ ] Update technical debt register (close TD-09..TD-13, TD-22)
