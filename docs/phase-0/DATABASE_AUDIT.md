# Phase 0 — Database Audit

**Date:** 2026-03-12

## 1. Engine and session

- SQLAlchemy 2.0 ORM, Pydantic-validated `DATABASE_URL` from settings (SQLite default for development, PostgreSQL for production via Docker Compose).
- `backend/app/infrastructure/database/session.py` — pool pre-ping enabled; PostgreSQL branch adds `pool_size`, `max_overflow`, `pool_recycle=1800`; SQLite branch adds `check_same_thread=False`.
- `get_db` yields a session with commit/rollback/close lifecycle — transaction boundaries correctly tied to request scope.

## 2. Migrations

Five revisions, linear chain `001` → `005`, verified by reading each `down_revision` value. All tables in `models.py` are covered by the union of the five revisions (cross-checked class names against upgrade bodies). No migration edits were made in Phase 0, and none will be made to released revisions in later phases.

Migration verification status:
- Fresh-database creation: **verified** (every test run builds from metadata; conftest uses `Base.metadata.create_all`).
- Upgrade from previous revision on a live database: **not executed** (no persistent database instance exists on this workstation) — recorded as a Phase 2 verification item.
- Rollback: **not exercised** — each migration defines a `downgrade`; verifying them is a Phase 2 item.

## 3. Tenant ownership

Every tenant-owned table carries `organization_id` (FK → organizations, `ON DELETE CASCADE`), and workspace-scoped tables carry `workspace_id` (FK → workspaces, `ON DELETE CASCADE`). Verified columns on: documents, tenders, organization profiles, company evidence, evidence contradictions, procurement sources, source opportunities, opportunity matches, monitor subscriptions, bid outcomes, submission records, knowledge assets, competitor records, user roles.

Index coverage for tenant columns is good: composite indexes exist on `(workspace_id, processing_status)`, `(organization_id, evidence_type)`, `(organization_id, user_id)` unique, `(organization_id, deduplication_hash)`, `(workspace_id, user_id)`.

## 4. Integrity findings

| ID | Finding | Severity | Note |
|---|---|---|---|
| DB-01 | `Tender` and `Document` are workspace-scoped, not organisation-scoped directly — org-level queries require a join through workspaces | LOW | Acceptable design; org isolation holds because workspaces carry organization_id |
| DB-02 | `ensure_default_workspace` creates the default org/workspace on demand in any environment | MEDIUM | Auto-creation in production would seed shared records; should be gated by environment (Phase 3) |
| DB-03 | No soft deletion anywhere; deletes are hard CASCADE | LOW | Documented choice, not a defect |
| DB-04 | SQLite is used for dev/test while PostgreSQL is used in production | MEDIUM | Column types and constraint semantics can diverge; migration parity tests needed in Phase 2 |
| DB-05 | `pool_recycle=1800` hardcoded in `session.py` | LOW | Should move to config (Phase 2) |
| DB-06 | No Row-Level Security in PostgreSQL | INFO | To be evaluated in Phase 3 |
| DB-07 | `PasswordResetToken` stores `token_hash` (SHA-256), single-use, expiry — correct design | OK | Verified |
| DB-08 | `UserSession` exists with expiry + revocation flags but no sweeper | MEDIUM | Phase 3 |

## 5. Data integrity procedures

- `scripts/backup_db.py` and `scripts/restore_db.py` exist for PostgreSQL dumps.
- No automatic backup scheduling — operational responsibility, documented for Phase 2 deployment guide.
