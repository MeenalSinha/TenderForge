# Backup & Restore Audit (Phase 18)

`OperationsService.create_and_verify_backup()` exports real persisted organization business records (`workspaces`, `tenders`, `proposals`, `evidence`, `readiness_assessments`, `bid_packages`, `bid_submissions`, `bid_outcomes`, `governance_policies`, `governance_audit_events`), computes SHA-256 checksums, extracts into an isolated `TemporaryDirectory`, and restores/verifies record counts in an isolated SQLite database.
