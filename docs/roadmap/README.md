# TenderForge — Phases 4 to 12 Enterprise Roadmap

**Project:** TenderForge (*From Tender to Trustworthy Proposal*)  
**Baseline:** Phases 0–3 Pre-Upgrade Gate **PASSED** (131/131 backend tests, 0 ruff errors in `backend/`, 0 frontend lint/tsc errors, 6/6 Vitest tests).

---

## Product Architecture

TenderForge is an evidence-driven enterprise procurement intelligence platform built on:
- **Backend:** Python 3.11, FastAPI, SQLAlchemy, Alembic, Pydantic Settings, Redis-backed rate limiting.
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS.
- **AI & Agents:** Multi-provider AI gateway + 5 specialised advisory agents (Tender Analyst, Compliance Officer, Evidence Researcher, Proposal Architect, Bid Auditor) coordinated via internal broker & Switch/MCP.
- **Security:** Default-deny JWT + session-backed auth, organisation/workspace isolation, server-side RBAC, SHA-256 evidence provenance, human-only approval/submission gates.

---

## Roadmap Phases & Dependencies

| Order | Phase | Directory | Status | Key Outcome |
|---|---|---|---|---|
| 0–3 | Pre-Upgrade Gate | `PHASE_0_TO_3_PRE_UPGRADE_GATE.md` | **VERIFIED** | Secure, isolated foundation |
| 4 | Document Intelligence | `phases/phase-04-document-intelligence/` | **IN_PROGRESS** | Async pipeline, OCR, table extraction, prompt-injection defense |
| 5 | Procurement Connectors 2.0 | `phases/phase-05-procurement-connectors/` | NOT_STARTED | Dynamic sources, SSRF hardening, deduplication, monitoring |
| 6 | ProofLink 2.0 & Evidence | `phases/phase-06-evidence-prooflink/` | NOT_STARTED | Evidence lifecycle, contradiction intelligence, approval invalidation |
| 7 | AI Gateway & Agents 2.0 | `phases/phase-07-ai-gateway-agents/` | NOT_STARTED | Central AI gateway, prompt versioning, agent permissions, evals |
| 8 | Opportunity Intelligence 2.0 | `phases/phase-08-opportunity-intelligence/` | NOT_STARTED | Dynamic org profiles, 9D scoring, explainable bid/no-bid |
| 9 | Proposal Engineering 2.0 | `phases/phase-09-proposal-engineering/` | NOT_STARTED | Grounded drafting, quality engine, immutable revisions, exports |
| 10 | Financial & Risk 2.0 | `phases/phase-10-financial-risk/` | NOT_STARTED | Decimal BOQ, dynamic policies, scenarios, risk governance |
| 11 | Amendment Monitoring 2.0 | `phases/phase-11-amendment-monitoring/` | NOT_STARTED | Semantic diff, materiality rules, impact propagation |
| 12 | Workflow & Collaboration 2.0 | `phases/phase-12-workflow-collaboration/` | NOT_STARTED | Unified state machines, human tasks, notifications, SLA, UI |
