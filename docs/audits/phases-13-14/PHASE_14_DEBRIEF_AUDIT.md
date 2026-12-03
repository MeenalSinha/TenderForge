# Phase 14 Debrief Audit

Inspected `BidOutcomeService.record_debrief()` and `POST /outcomes/{id}/debrief`.
- Supports 5 dimensions (`commercial`, `technical`, `compliance`, `organizational`, `process`) and validates `structured_scores` in `[0, 100]`.
- Partial updates preserve previously recorded non-None notes instead of erasing omitted fields.
- Updates append a `BidOutcomeRevision` audit entry (`change_reason="Structured debrief updated"`) preserving prior debrief snapshots.
