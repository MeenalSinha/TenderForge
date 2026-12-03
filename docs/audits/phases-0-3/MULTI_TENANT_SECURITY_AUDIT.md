# TenderForge — Multi-Tenant Security Audit

**Verified:** 2026-12-03

---

## Tenant Model

Every tenant-owned resource carries either `organization_id` (org-scoped) or `workspace_id` (workspace-scoped, where workspace itself carries `organization_id`).

```
Organization ──< Workspace ──< Document
             ──< Workspace ──< Tender ──< TenderRequirement
             ──< OrganizationMember
             ──< CompanyEvidence
             ──< OrganizationProfile
             ──< Invitation
```

---

## Authentication → Tenant Resolution Chain

```
JWT Bearer token
    └─ decode_access_token (signature + expiry + algorithm)
    └─ UserSession lookup (token_hash, is_revoked=False, expires_at > now)
    └─ User lookup (is_active=True)
    └─ OrganizationMember lookup (user_id, org_id from JWT claim)
           └─ status == "active"  ← FIXED this audit
    └─ Returns Principal(user_id, email, role, org_id, workspace_ids)
```

This chain is enforced by `authenticate_user` in `rbac.py`. All 24 protected route modules use this dependency.

---

## Tenant Isolation in Service Layer

Service methods that query tenant-owned data filter by `workspace_id` or `organization_id`:

| Service | Filter pattern |
|---------|---------------|
| `DocumentService.list_documents` | `workspace_id` parameter |
| `TenderService.list_tenders` | `workspace_id` parameter |
| `EvidenceService.search_evidence` | `organization_id` path parameter |
| `EvidenceService.get_or_create_profile` | `organization_id` path parameter |
| `ComplianceService` | via `tender_id` → workspace → org |
| `ProposalService` | via `tender_id` → workspace → org |

---

## `resolve_organization` and `resolve_workspace`

`backend/app/api/dependencies/tenant.py` provides two guards that can be called from route handlers:

- `resolve_organization(db, principal, organization_id)` — verifies membership, checks `status == "active"`, returns 404 if not a member (never 403)
- `resolve_workspace(db, principal, workspace_id)` — looks up workspace, verifies org membership, checks `status == "active"`, returns 404

These are **available** as dependencies but are not automatically applied to all routes — routes that accept `organization_id` or `workspace_id` as path/query parameters should call these explicitly. Current coverage is partial (invitations, organizations routes use them; most other routes rely on service-layer filtering).

---

## Existing Tenant Isolation Tests

`tests/security/test_tenant_isolation.py` — 7 tests:

| Test | What it checks |
|------|---------------|
| `test_cross_org_document_access_blocked` | Document from org A not accessible to org B user |
| `test_cross_org_workspace_access_blocked` | Workspace from org A not accessible to org B |
| `test_cross_org_evidence_access_blocked` | Evidence from org A not accessible to org B |
| `test_cross_org_tender_access_blocked` | Tender from org A not accessible to org B |
| `test_valid_org_access_succeeds` | Member of org A can access org A resources |
| `test_valid_workspace_access_succeeds` | Member of org A can access org A workspaces |
| `test_suspended_member_isolation` | Suspended member cannot access resources |

All 7 pass in the current suite.

---

## Known Gap: Resource-Level IDOR

The existing tests use the tenant isolation helper functions directly. They do not test the HTTP endpoints with forged resource IDs from a different tenant.

**Example untested scenario:**
- User A is authenticated to Org A
- User A requests `GET /documents/{doc_id}` where `doc_id` belongs to Org B
- The service layer returns `None` for a missing document → 404
- But the test does not confirm this via HTTP; it tests the service call directly

This is tracked as NEW-08. Phase 4 should add API-level IDOR tests that:
1. Create a resource in Org B
2. Authenticate as a user in Org A
3. Request the Org B resource ID via HTTP
4. Assert HTTP 404

---

## Background Operations

Document processing runs synchronously in the request thread (TD-20). There are no background jobs that could lose tenant context. When background processing is introduced (Phase 4), every job must carry and enforce the originating `organization_id`/`workspace_id` context.

---

## Summary

| Property | Status |
|----------|--------|
| Org membership enforced at auth layer | ✅ Fixed this audit (suspension check added) |
| Workspace scoped via org membership | ✅ tenant.py resolve_workspace |
| Service-layer tenant filters | ✅ Present on all major list/search operations |
| HTTP-level IDOR tests | ⚠️ OPEN — NEW-08 |
| Background job tenant context | N/A — no background jobs yet |
