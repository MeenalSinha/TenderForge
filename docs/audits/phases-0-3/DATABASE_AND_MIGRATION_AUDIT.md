# TenderForge — Database & Migration Audit

**Verified:** 2026-12-03

---

## Migration Chain

| Revision | Down revision | Description |
|----------|--------------|-------------|
| `001_initial_schema` | None | Initial schema |
| `002_phase2_models` | `001_initial_schema` | Org profiles, evidence, ProofLink, compliance, financial |
| `003_phase3_models` | `002_phase2_models` | Bid intelligence, amendment, risk, proposal |
| `004_phase4_auth_models` | `003_phase3_models` | Users, auth, sessions, RBAC |
| `005_phase5_procurement_intelligence` | `004_phase4_auth_models` | Procurement, opportunities, monitoring |
| `006_phase3_identity_security` | `005_phase5_procurement_intelligence` | Invitations, session `last_seen_at`, member `status` |

Chain is linear (no branches). Verified with `alembic script.walk_revisions()`.

---

## Migration Cycle Test (actual execution 2026-12-03)

```
DATABASE_URL=sqlite:///./temp_migration_test.db

alembic upgrade head    exit=0  ✅
alembic downgrade -1    exit=0  ✅  (reverts 006)
alembic upgrade head    exit=0  ✅  (re-applies 006)
```

SQLite compatibility confirmed. PostgreSQL compatibility not tested in this environment (no PostgreSQL instance available) — classified IMPLEMENTED_BUT_UNVERIFIED.

---

## ORM / Migration Consistency

### Finding: `OrganizationMember.status` column missing from ORM

Migration 006 adds:
```sql
ALTER TABLE organization_members ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'active';
```

The `OrganizationMember` ORM model in `models.py` did not declare this column. Alembic applies the migration at the database level, but SQLAlchemy queries would not include the column in ORM objects.

**Fix:** Added to `models.py`:
```python
status = Column(String(32), default="active", nullable=False)  # active, suspended
```

### All other migration columns verified against ORM

| Table | Migration column | ORM column | Match |
|-------|-----------------|-----------|-------|
| `invitations` | 9 columns incl. `token_digest`, `expires_at` | `Invitation` model | ✅ |
| `user_sessions` | `last_seen_at` (migration 006) | `UserSession.last_seen_at` | ✅ |
| `organization_members` | `status` (migration 006) | `OrganizationMember.status` | ✅ Fixed |
| `password_reset_tokens` | `token_hash`, `is_used`, `expires_at` | `PasswordResetToken` model | ✅ |

---

## Schema Standards Compliance

| Standard | Status |
|----------|--------|
| UUID string primary keys | ✅ All models use `String(36)` PK with `generate_uuid` default |
| `created_at` / `updated_at` timestamps | ✅ Present on all models |
| `__tablename__` explicit | ✅ All models |
| Tenant FK with `ON DELETE CASCADE` | ✅ `organization_id` and `workspace_id` FKs |
| Composite tenant indexes | ✅ e.g. `ix_documents_workspace_status`, `ix_org_members_org_user` |
| Unique constraints for business identity | ✅ `ix_org_members_org_user` (unique), `ix_invitations_token_digest` (unique) |
| `Numeric` for financial values | ✅ `financial_service.py` uses `Decimal` throughout |
| `DateTime(timezone=True)` for timestamps | ✅ Security-critical timestamps (sessions, invitations, resets) |

---

## Transaction Boundaries

One transaction per HTTP request via `get_db` (commit on success, rollback on exception, always close). Services receive the `Session` from DI; they do not create their own sessions.

The only `db.commit()` calls outside of services that was checked: none found in route files.

---

## Remaining Gaps

| Gap | Severity | Note |
|-----|----------|------|
| PostgreSQL migration test | MEDIUM | No PostgreSQL instance in audit environment |
| `DateTime` timezone consistency | LOW | Some older models use `DateTime` (naive) instead of `DateTime(timezone=True)` — functionally fine for SQLite tests but may cause issues with PostgreSQL timezone handling |
| Soft deletion not implemented | INFO | As per database steering: not used. Hard deletes with FK cascades. |
