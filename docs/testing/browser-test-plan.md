# TenderForge Browser Test Plan

## Scope
End-to-end browser verification of the TenderForge single-server FastAPI + React SPA application at `http://127.0.0.1:8000/`.

## Tested Pages & Workflows
- **Authentication & Session**: Initial unauthenticated load, invalid login, validation errors, organization registration, reload persistence, sign out, and auth form state reset.
- **Navigation & Core Views (24+ screens)**: Dashboard, Opportunities, Tenders, Portfolio (`PortfolioIntelligenceView`), Connectors, Document Intelligence, AI Agents, Evidence Library, ProofLink, Compliance, Proposal Studio, Financial Workspace, Risk Management, Bid Readiness, Bid Outcomes, Amendments, Deadlines & Alerts, Switch War Room, Workflow History, Integrations, Team Management, Governance & Audit, Operational Readiness, and Settings.
- **Responsive Viewports**: Desktop (`1440x900`), Laptop (`1366x768`), Tablet (`768x1024`), and Mobile (`390x844`).
- **Roles Covered**: Admin (freshly registered isolated QA organization), plus verification of Viewer/Author/Reviewer RBAC restrictions in backend API/unit tests.

## Browser & Automation Stack
- Interactive Exploratory QA: Chrome via `browser` subagent.
- Automated Regression E2E: Playwright Chromium (`tests/e2e/test_browser_e2e.py`) with screenshots in `docs/testing/browser-screenshots/`.
