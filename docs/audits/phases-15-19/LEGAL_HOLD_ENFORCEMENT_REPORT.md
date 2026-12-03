# Legal Hold Enforcement Report (Phase 17)

`ExportService.revoke_package()` enforces `GovernanceService.assert_not_under_legal_hold()` for both `bid_package` and `tender`, blocking revocation/deletion while a hold is active.
