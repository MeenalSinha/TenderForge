# Requirements — Phase 15: Portfolio Intelligence, Performance Analytics & Strategic Bid Planning

1. Organization-level portfolio analytics aggregating active bids, lifecycle stages, won/lost/cancelled/withdrawn outcomes, verified vs unverified breakdown, pipeline value, and awarded contract value (by currency using `Decimal`).
2. Outcome-aware performance analysis by procurement category, issuing authority/buyer, bid size tier, and readiness/compliance health with explicit sample-size and completeness disclosures.
3. Defensible conversion & pipeline forecasting with historical conversion rate, uncertainty/sample-size notices, and no fabricated win probabilities.
4. Strategic bid planning: deadline conflict detection, portfolio concentration warnings, workload visibility, and opportunity prioritization preserving non-compensable mandatory eligibility gates.
5. Tenant-isolated API endpoints extending `portfolio.py` and `analytics.py`, plus `PortfolioIntelligenceView.tsx` wired to live backend APIs.
