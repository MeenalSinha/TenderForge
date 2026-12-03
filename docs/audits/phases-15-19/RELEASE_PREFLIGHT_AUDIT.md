# Release Preflight Audit (Phase 19)

`OperationsService.get_release_preflight(db)` verifies `database_connectivity` (`SELECT 1`), `jwt_secret_configured`, `production_secret_not_default`, `debug_disabled_in_production`, `storage_path_writable` (disk probe), and `cors_origins_configured`.
