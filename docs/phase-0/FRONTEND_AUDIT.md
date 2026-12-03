# Phase 0 — Frontend Audit

**Date:** 2026-03-12

## 1. Technology stack (verified)

- React 18.3, React-DOM 18.3
- TypeScript 5.4 (strict mode — `tsconfig.json` inspected)
- Vite 5.3 (dev server port 3000, proxy `/api` → `http://127.0.0.1:8000`)
- Tailwind CSS 3.4
- lucide-react 0.395 (icon library)
- No other runtime dependencies.

## 2. Build status

| Check | Result |
|---|---|
| `npm ci` | 0 errors |
| TypeScript type check | 0 errors |
| Production build | 1540 modules, 370 KB JS, 44 KB CSS |

## 3. View inventory (30 views verified)

| View | File | Data source |
|---|---|---|
| Dashboard | DashboardView.tsx | `/tenders`, `/opportunities` via apiRequest |
| Agent Activity | AgentActivityView.tsx | API-driven |
| Tender Intelligence | IntelligenceView.tsx | API-driven |
| Requirements | RequirementsView.tsx | API-driven |
| Compliance | ComplianceView.tsx | API-driven |
| Evidence Library | EvidenceLibraryView.tsx | API-driven |
| ProofLink | ProofLinkView.tsx | API-driven |
| Proposal Studio | ProposalStudioView.tsx | API-driven |
| Bid Audit | BidAuditView.tsx | API-driven |
| Human Approval | HumanApprovalView.tsx | API-driven |
| Financial BOQ | FinancialBOQView.tsx | API-driven |
| Risks | RisksView.tsx | API-driven |
| Deadlines | DeadlinesView.tsx | API-driven |
| Opportunities | OpportunitiesView.tsx | API-driven |
| Procurement Sources | ProcurementSourcesView.tsx | **Static demo entries** (HCA-12) |
| Amendments | AmendmentsView.tsx | API-driven |
| Market Intelligence | MarketIntelligenceView.tsx | API-driven |
| Competitor Benchmarks | CompetitorBenchmarksView.tsx | API-driven |
| Bid Learning | BidLearningView.tsx | API-driven |
| Portfolio | PortfolioView.tsx | API-driven |
| Workflow History | WorkflowHistoryView.tsx | API-driven |
| Switch War Room | SwitchWarRoomView.tsx | API-driven |
| Org Profile | OrgProfileView.tsx | API-driven |
| Team Permissions | TeamPermissionsView.tsx | API-driven |
| Settings | SettingsView.tsx | Partially hardcoded (Switch URL default — HCA-13) |
| Analytics | AnalyticsView.tsx | API-driven |
| Bid Strategy | BidStrategyView.tsx | API-driven |
| Deliverables | DeliverablesView.tsx | API-driven |
| Knowledge Library | KnowledgeLibraryView.tsx | API-driven |
| Tender Monitoring | TenderMonitoringView.tsx | API-driven |

## 4. API client

`frontend/src/api/client.ts` implements a single `apiRequest<T>()` function. Base is `/api/v1` (relative). The Vite proxy forwards to the backend in development. No hardcoded absolute URLs except the Switch URL input default (HCA-13). Error handling propagates to the caller; console.error on failure.

## 5. Authentication state

`App.tsx` — authentication state managed in React `useState`. On mount, calls `/auth/me` to restore session from an existing cookie/header. Login calls `/auth/login`, register calls `/auth/register`, logout calls `/auth/logout`. Navigation is conditional on `isAuthenticated` and `currentUser.role`. No fabricated user objects.

## 6. Gaps and findings

| ID | Finding | Severity | Phase |
|---|---|---|---|
| FE-01 | No `test` script — no unit or component tests | HIGH | 2 |
| FE-02 | No `lint` script — no ESLint configured | MEDIUM | 2 |
| FE-03 | No `format` script — no Prettier | LOW | 2 |
| FE-04 | ProcurementSourcesView has static demo connector entries | LOW | 2 |
| FE-05 | SettingsView Switch URL default hardcoded | LOW | 3 |
| FE-06 | No error boundary component wrapping view subtree | MEDIUM | 2 |
| FE-07 | No loading skeleton / empty state standardisation | LOW | 2 |
| FE-08 | No global notification/toast system | MEDIUM | 2 |
| FE-09 | Frontend route guards are display-only; server must enforce | Known — Phase 3 |
