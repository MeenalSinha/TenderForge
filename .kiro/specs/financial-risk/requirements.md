# Phase 10 Kiro Specification — Financial Intelligence & Risk Management 2.0
- Preserve Decimal arithmetic with `ROUND_HALF_UP` and `TWOPLACES = Decimal("0.01")`.
- Reject non-positive quantities (`<= 0`) and negative unit rates (`< 0`).
- Enforce human-only risk acceptance/resolution for High-severity risks.
