# Phase 14 Outcome Provenance & Revision Audit

Inspected `BidOutcomeService.record_bid_outcome()` and `BidOutcomeService.verify_outcome()`.
- Validates ISO-4217 currencies via `SUPPORTED_ISO_CURRENCIES`, rejects negative/contradictory outcomes (`won` with `primary_loss_reason`, `cancelled`/`withdrawn` with winning bidder/amount), and stores `Decimal` strings.
- `verify_outcome()` rejects `human_entered` outcomes lacking an official `outcome_source` or valid non-revoked/non-expired `CompanyEvidence`, and requires a non-empty `source_reference`.
- Material outcome corrections reset `verified_official` to `pending_reverification` and record complete before/after snapshots in `BidOutcomeRevision` using `max(revision_number) + 1`.
