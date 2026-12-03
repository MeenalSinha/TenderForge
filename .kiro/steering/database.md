---
inclusion: always
---

# TenderForge — Database Steering

## ORM standards
- SQLAlchemy 2.0 declarative models in `backend/app/infrastructure/database/models.py`.
- Every model: UUID string primary key, `created_at`/`updated_at` timestamps (UTC), and explicit `__tablename__`.
- Column types: `String(36)` for UUIDs, `Text` for long content, `Numeric(precision, scale)` for financial values, `DateTime(timezone=True)` for timestamps.
- No mutable default arguments; use `default=lambda: uuid4().hex` style factories.

## Migration conventions
- Alembic revisions live in `backend/alembic/versions/`, named `NNN_description.py` with a sequential chain.
- Never edit a released historical migration to conceal a defect. New changes = new revisions.
- Every migration must define both `upgrade()` and a best-effort `downgrade()`.
- Before writing a migration: inspect the current model, the previous revision, and plan existing-record compatibility (nullable-then-backfill for new non-null columns).
- New migration must be tested against (1) a fresh database and (2) a database at the previous revision.

## Tenant relationships
- Tenant ownership uses FK columns with `ON DELETE CASCADE`: `organization_id` → organizations, `workspace_id` → workspaces (workspace itself carries `organization_id`).
- Org-scoped queries join through workspaces when the entity is workspace-scoped.
- Composite indexes on tenant columns: `(workspace_id, processing_status)`, `(organization_id, evidence_type)`, `(organization_id, user_id)` unique, `(organization_id, deduplication_hash)`, `(workspace_id, user_id)`.

## Foreign keys and constraints
- All relationships declared with explicit FK and `ON DELETE` behaviour. Referential integrity is enforced by the database, not the application.
- Unique constraints where business identity demands it (org member uniqueness, deduplication hash).

## Transaction boundaries
- One transaction per HTTP request via the `get_db` dependency (commit on success, rollback on exception, always close).
- Services receive the `Session`; they do not create their own sessions in request context.
- Long-running operations (document parsing, AI extraction) should not hold a write transaction open — Phase 2 background-job foundation will separate these.

## Soft deletion
- Not used. Deletes are hard, protected by FK cascades. If soft deletion is introduced later, it must include a `deleted_at` column, query-default filters, and a migration.

## Data retention
- Audit records, security events, and bid outcome history are retained indefinitely by default.
- Documents and extracted content are retained as long as the parent tender exists (cascade).
- PLANNED (later phases): configurable retention policies per organisation for uploaded raw binaries.

## Backup requirements
- `scripts/backup_db.py` and `scripts/restore_db.py` exist for PostgreSQL dump/restore. Run a backup before any migration on a populated database.
- Docker volume `tenderforge_postgres_data` holds production data; document storage volume `tenderforge_storage` holds uploaded files. Both must be included in any backup procedure.
- Never run destructive migrations or `downgrade()` on production data without a verified backup.
