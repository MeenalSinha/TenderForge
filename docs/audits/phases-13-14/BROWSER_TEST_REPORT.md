# Browser Test Report — Phases 13 & 14

**Status:** **BLOCKED**

Headless browser automation (Playwright/Chromium) is not available in this sandbox environment.

## Reproducible Manual Verification Steps
1. Start backend (`uvicorn backend.app.main:app --reload`) and frontend (`npm run dev` inside `frontend/`).
2. Log in as an `Approver` user and select a tender.
3. Open **Bid Readiness & Handover** (`bid_readiness` tab): click **Assess Readiness**, verify blocking/warning/passed checks, click **Generate Package**, **Verify**, **Download**, **Handover**, and **Revoke**.
4. Open **Outcomes & Debriefs** (`bid_outcomes` tab): verify analytics KPIs, sample-size notice, **Generate Insights**, and **Approve/Reject** learning recommendations.
