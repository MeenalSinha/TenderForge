# Phase 14 Analytics & Sample-Size Audit

Inspected `BidOutcomeService.get_closed_loop_learning()`.
- Counts all 4 states (`won`, `lost`, `cancelled`, `withdrawn`).
- Computes win rate and statistical threshold `min_sample_size_for_statistical_projection` (from config, default `5`) strictly over `eligible_decided_outcomes = won + lost`, excluding `cancelled` and `withdrawn`.
- Aggregates won contract value using `Decimal` grouped per currency (`won_value_by_currency`), avoiding blind multi-currency summation.
- Uses honest descriptive frequency notices rather than claiming a predictive statistical model is active.
