---
inclusion: always
---

# TenderForge — Security Steering

## Authentication
- JWT HS256 signed with a cryptographically random secret supplied via environment variable only. Never shipped as a code default.
- Tokens validated by `decode_access_token` in `security_auth.py` — expiry, signature, and algorithm checked. Reject tokens with any validation failure.
- Bcrypt password hashing; `BCRYPT_ROUNDS >= 12` enforced at production startup.
- Password reset tokens: cryptographically random, SHA-256 hashed before storage, single-use (`is_used` flag), 1-hour expiry.
- Production startup rejects: missing/weak JWT secret, bcrypt rounds < 12, wildcard CORS, `AI_PROVIDER=mock`.

## Session management
- `UserSession` records track active sessions; logout deletes the session record.
- Access token lifetime is 24 hours (configurable via `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`). No refresh token mechanism exists yet (Phase 3).
- PLANNED (Phase 3): token deny-list for revoked access tokens; session sweeper for expired records.

## RBAC
- Five roles in hierarchy: Viewer < Author < Reviewer < Approver < Admin.
- Role enforcement via `require_role(Role.X)` FastAPI dependency using `get_current_user_claims`.
- Identity comes from verified JWT Bearer token only. `X-User-Role` and `X-User-Id` custom headers are untrusted and must never override JWT claims.
- The `rbac.enabled` config kill-switch (returns "Admin" when false) must be removed in Phase 3.
- All permission checks must be enforced server-side. Frontend navigation visibility is cosmetic only.

## Tenant isolation
- Every tenant-owned resource carries `organization_id` or `workspace_id` FK.
- Service queries must filter by the authenticated caller's resolved organisation — not by a client-supplied parameter alone.
- PLANNED (Phase 3): membership resolution at every resource endpoint; cross-tenant access returns 404 not 403 to avoid confirming resource existence to unauthorised callers.

## Secret management
- Secrets come from environment variables or a secret manager. No secrets in source code, YAML config files, Docker images, or logs.
- The `masked_dict()` method on `Settings` redacts `AI_API_KEY` and `DATABASE_URL`. Extend it for any new secret field.
- Never log JWT tokens, passwords, refresh tokens, API keys, or private keys.

## Document and file security
- Filename sanitisation: strip path separators, null bytes, control characters, traversal sequences.
- Extension allow-list from `document_processing.yaml`.
- Magic byte verification for binary formats (PDF, DOCX, XLSX).
- File size limit enforced before content processing (`MAX_UPLOAD_SIZE_BYTES`).
- Storage paths derived from server-generated IDs, never from client-supplied filenames.

## SSRF protection
- `BaseProcurementConnector.validate_security` blocks private IP ranges, loopback addresses, and plaintext HTTP unless explicitly enabled.
- All external HTTP calls from the backend must go through validated connector or explicit allow-listed paths.

## Injection protection
- All database queries use SQLAlchemy ORM parameterised queries. No string interpolation in queries.
- Prompt templates for AI agents must not include unescaped user-controlled tender content in a way that allows instruction injection. Treat tender document text as data, not instructions.
- Document content passed to AI must be wrapped in clearly delimited data blocks in the prompt.

## API security
- CORS: explicit origin list; wildcard rejected in production.
- Security headers on every response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Referrer-Policy`, `Permissions-Policy`.
- Request size limits enforced at nginx (50 MB body limit) and application layer (`MAX_UPLOAD_SIZE_BYTES`).
- PLANNED (Phase 3): login rate limiting; request-level rate limiting.

## Audit integrity
- Security events (login, logout, password reset, role change, permission denial) must be recorded in the audit log.
- Audit records must include: event type, actor, organisation context, target resource, timestamp, correlation ID, outcome.
- Ordinary users must not be able to modify or delete audit records.
- Do not log sensitive values in audit records (see secret management above).
