# Segregation of Duties Audit (Phase 17)

`ApprovalService.record_decision()` now queries active `GovernancePolicy("segregation_of_duties")` and invokes `GovernanceService.enforce_segregation_of_duties(user_id, latest_rev.author_id, "proposal_approval")`, preventing authors from self-approving proposals.
