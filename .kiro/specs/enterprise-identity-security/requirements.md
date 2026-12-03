# Enterprise Identity & Security — Requirements

## 1. Overview
Upgrade TenderForge's existing authentication, organisation management, workspace isolation, RBAC, and audit mechanisms into a dependable enterprise security foundation. Builds on the existing `auth_service.py`, `security_auth.py`, `rbac.py`, and `004_phase4_auth_models.py` migration — strengthening, not replacing.

## 2. User Stories and Acceptance Criteria (EARS)

### US-10: Default-deny authentication
**As a** security engineer, **I want** every resource endpoint to require authentication **so that** unauthenticated callers cannot read or write data.
- WHEN any resource endpoint (documents, tenders, evidence, compliance, proposals, etc.) is called without a Bearer token THE SYSTEM SHALL return 401.
- WHEN the Bearer token is expired or invalid THE SYSTEM SHALL return 401 with a clear message.
- WHEN the health endpoint is called without a token THE SYSTEM SHALL return a response (health is public).
- WHEN the auth endpoints (login, register, reset) are called without a token THE SYSTEM SHALL accept the request (they are explicitly whitelisted).

### US-11: Tenant membership resolution
**As a** security engineer, **I want** every request to verify the caller belongs to the target organisation **so that** cross-tenant access is impossible.
- WHEN an authenticated caller accesses a workspace-scoped resource THE SYSTEM SHALL verify membership in the workspace's organisation before returning data.
- WHEN the caller is not a member of the target organisation THE SYSTEM SHALL return 404 (not 403) to avoid confirming resource existence.
- WHEN the caller is a member THE SYSTEM SHALL apply their role within that organisation.

### US-12: Server-side RBAC on all routes
**As a** security engineer, **I want** role checks enforced server-side on every mutating endpoint **so that** frontend role visibility is never the security boundary.
- WHEN a Viewer calls a write endpoint THE SYSTEM SHALL return 403.
- WHEN an Author calls an approval endpoint THE SYSTEM SHALL return 403.
- WHEN an Admin calls any endpoint THE SYSTEM SHALL permit access.
- WHEN RBAC is disabled via config THE SYSTEM SHALL continue to enforce authentication (the kill-switch must be removed).

### US-13: Secure token and session lifecycle
**As a** user, **I want** my session to be properly managed **so that** logout invalidates my access.
- WHEN a user logs out THE SYSTEM SHALL delete the UserSession record and the token becomes non-operational.
- WHEN an access token is presented after logout THE SYSTEM SHALL reject it (session check on every request to protected routes, or deny-list entry).
- WHEN a password-reset token is used once THE SYSTEM SHALL mark it used and reject it on reuse.
- WHEN a password-reset token expires THE SYSTEM SHALL reject it and return a clear expiry message.

### US-14: Organisation management
**As an** admin, **I want** to manage my organisation profile **so that** members have correct context.
- WHEN an organisation is created THE SYSTEM SHALL require a unique slug and name.
- WHEN an authenticated admin reads organisation details THE SYSTEM SHALL return the full profile.
- WHEN an unauthenticated caller reads organisation details THE SYSTEM SHALL return 401.

### US-15: Workspace access control
**As an** admin, **I want** workspaces to be isolated **so that** members of one workspace cannot see another.
- WHEN a workspace is created THE SYSTEM SHALL associate it with an organisation and an owner.
- WHEN a user queries workspace resources THE SYSTEM SHALL scope results to their verified organisation membership.

### US-16: Secure invitation lifecycle (PLANNED Phase 3)
**As an** admin, **I want** to invite users by email **so that** they can join my organisation.
- WHEN an invitation is created THE SYSTEM SHALL generate a cryptographically random token stored only as a digest.
- WHEN an invitation is accepted THE SYSTEM SHALL mark it used and create the membership record.
- WHEN an invitation expires or is revoked THE SYSTEM SHALL reject any acceptance attempt.
- WHEN duplicate invitations are created THE SYSTEM SHALL surface a clear error rather than creating duplicates.

### US-17: Audit events for security-relevant operations
**As an** operator, **I want** an audit trail of sensitive actions **so that** I can investigate incidents.
- WHEN a user logs in THE SYSTEM SHALL record a login event with actor, timestamp, IP, and outcome.
- WHEN a user is denied access THE SYSTEM SHALL record a permission-denial event.
- WHEN a role is changed THE SYSTEM SHALL record the old and new role, actor, and target.
- WHEN an audit record is created THE SYSTEM SHALL NOT contain JWT tokens, passwords, or API keys.

### US-18: IDOR protection
**As a** security engineer, **I want** resource IDs to be validated against ownership **so that** substituting another tenant's ID fails.
- WHEN a caller supplies a document ID belonging to a different organisation THE SYSTEM SHALL return 404.
- WHEN a caller supplies a tender ID belonging to a different workspace THE SYSTEM SHALL return 404.
- WHEN a caller supplies another user's session ID THE SYSTEM SHALL return 404.

### US-19: Privilege escalation protection
**As a** security engineer, **I want** role and JWT claims to be immutable by the caller **so that** privilege escalation is impossible.
- WHEN a JWT is presented with a modified role claim THE SYSTEM SHALL reject it (signature invalidated by modification).
- WHEN a user attempts to assign themselves a higher role THE SYSTEM SHALL return 403.
- WHEN a spoofed `X-User-Role` header is included THE SYSTEM SHALL ignore it entirely.

## 3. Non-functional requirements
- All 101 existing tests continue to pass.
- No destructive database migrations; new migrations are additive.
- No existing business functionality broken.
- Security tests cover every acceptance criterion above.
