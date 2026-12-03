# Navigation Architecture

Defined in `frontend/src/components/layout/Sidebar.tsx` (`NAV_GROUPS`) with zero duplicate entries:
1. **Workspace**: Dashboard, Opportunities, Tenders, Portfolio, Connectors
2. **Intelligence**: Document Intelligence, AI Agents, Evidence Library, ProofLink, Compliance, Knowledge Library, Market Intelligence, Competitor Benchmarks
3. **Bid Management**: Requirements & Criteria, Bid / No-Bid Strategy, Proposal Studio, Financial Workspace, Independent Bid Audit, Risk Management, Human Approvals, Bid Readiness, Bid Packages, Bid Outcomes, Closed-Loop Learning
4. **Monitoring**: Amendments, Tender Monitoring, Deadlines & Alerts, Switch War Room, Workflow History
5. **Administration**: Integrations, Team Management, Organization Profile, Governance & Audit, Analytics & Reports, Operational Readiness, Settings

The top bar (`Header.tsx`) provides active tender/workspace selection, estimated value badge, global search, notification navigation, organization switcher, and account sign-out.
