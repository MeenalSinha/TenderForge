# Design — Phase 15: Portfolio Intelligence

- Extend `PortfolioService` (`backend/app/services/portfolio_service.py`) with:
  - `get_organization_portfolio_intelligence(db, organization_id, category=None, buyer=None, status_filter=None, days=None)`
  - `get_strategic_bid_plan(db, organization_id, window_days=14)`
- Reuse persisted `Workspace`, `Tender`, `BidEvaluation`, `BidSubmissionRecord`, `BidOutcomeRecord`, `TenderAmendment`, `TenderDeadline`, `BidReadinessAssessment`, `HumanTask`, and `SourceOpportunity` / `OpportunityMatch` records.
- Use `Decimal` grouped by currency for all monetary aggregations; compute win rate strictly over eligible decided (`won + lost`) outcomes; surface sample-size warnings when `eligible_decided < min_sample_size_for_statistical_projection`.
- Expose via `GET /api/v1/portfolio/organization/intelligence` and `GET /api/v1/portfolio/organization/strategic-plan` in `backend/app/api/routes/portfolio.py`, protected by `authenticate_user`, `require_role(Role.VIEWER)`, and `resolve_organization`.
- Add `PortfolioIntelligenceView.tsx` wired into `Sidebar.tsx` and `App.tsx`.
