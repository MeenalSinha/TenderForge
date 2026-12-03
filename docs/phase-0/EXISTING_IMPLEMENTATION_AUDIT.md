# Phase 0 — Existing Implementation Audit

**Date:** 2026-03-12
**Baseline commit:** `cee0f86` (branch `main`, clean working tree)
**Audit method:** Direct source inspection of every module listed below; commands executed and results recorded in `BASELINE_VERIFICATION_REPORT.md`.

Everything in this document was verified by reading the actual source files. Where a claim could not be verified, it is marked **UNVERIFIED**.

## 1. Repository baseline

| Item | Value |
|---|---|
| Root | `c:\Users\Meenal Sinha\Downloads\TenderForge-1` |
| Branch | `main` (tracks `origin/main`, up to date) |
| HEAD | `cee0f86` — "fix(ide): configure pyrefly.toml, pyrightconfig.json, and vscode settings" |
| Working tree | Clean — no uncommitted user work at audit start |
| Python | 3.14.2 (system), pip 26.1.2 |
| Node | v22.19.0, npm 11.6.0 |

Top-level layout: `backend/`, `frontend/`, `config/`, `docker/`, `docs/`, `scripts/`, `tests/`, `demo/`, plus `docker-compose.yml`, `docker-compose.dev.yml`, `pyproject.toml`, `pytest.ini`, `alembic.ini`, `.env.example`.

## 2. Backend inventory (verified)

### 2.1 Application core
- `backend/app/main.py` — ASGI app factory. Registers 24 routers, three ASGI middlewares (correlation ID, security headers, CORS), three centralised exception handlers producing a uniform `ResponseEnvelope`, and optional SPA static hosting from `frontend/dist`.
- `backend/app/core/` — `config.py` (Pydantic-settings central engine, 9 YAML config files), `rbac.py` (role hierarchy + JWT dependency), `security_auth.py` (bcrypt, PyJWT, token hashing), `security.py` (filename sanitisation, magic-byte verification, SHA-256), `exceptions.py`, `errors.py`, `logging.py` (JSON logging + correlation context).

### 2.2 API surface (24 route modules, 96 endpoints verified by decorator scan)
| Module | Endpoints | Module | Endpoints |
|---|---|---|---|
| auth | 7 | organizations | 7 |
| optimizations | 8 | documents | 5 |
| evidence | 5 | tenders | 5 |
| financial | 5 | knowledge | 6 |
| market | 5 | monitoring | 5 |
| opportunities | 5 | proposals | 6 |
| switch | 6 | bid_outcomes | 4 |
| risks | 4 | procurement_sources | 4 |
| bid_decision | 3 | deadlines | 3 |
| prooflink | 3 | health | 3 |
| portfolio | 2 | workflow | 2 |
| analytics | 1 | compliance | 2 |

### 2.3 Services (33 modules verified in `backend/app/services/`)
Covering: documents, processing, tenders, intelligence, compliance, evidence, prooflink (basic + advanced), proposals, revisions, optimization, approvals, financial, exports, risks, deadlines, monitoring, amendments, opportunities, opportunity matching, market intelligence, bid decision, bid outcomes, portfolio, analytics, knowledge library, organizations, auth, audit, workflow orchestration, switch room integration.

### 2.4 Agents
Five agent definitions live in `config/agents/*.yaml` (tender_analyst, compliance_officer, evidence_researcher, proposal_architect, bid_auditor) with prompt templates in `config/agents/prompts/` and `config/prompts/`. The runtime registry is `backend/app/domain/agents/registry.py`. **Verified present; runtime execution behaviour covered by `tests/unit/test_agent_tools.py` (passing).**

### 2.5 AI infrastructure
`backend/app/infrastructure/ai/` — `base.py`, `factory.py`, `mock_adapter.py` (deterministic dev provider), `openai_adapter.py` (OpenAI-compatible; used for openai/gemini/anthropic/ollama via base URL). The factory raises `AIConfigurationRequiredError` through `MissingConfigProvider` when no provider is configured — no fabricated intelligence.

### 2.6 Procurement integrations
`backend/app/integrations/procurement/` — `base_connector.py` (SSRF guardrails, canonical opportunity model), `manual_connector.py`, `open_tender_connector.py`, `mock_sandbox_connector.py`, `connector_registry.py`. Registry maps `manual_import`, `open_contracting`, `government_portal`, `mock_sandbox`.

### 2.7 Database
SQLAlchemy 2.0 ORM with ~45 model classes (`backend/app/infrastructure/database/models.py`, 900+ lines), 5 Alembic revisions (chain verified: `001` → `005`), session management with pool pre-ping and PostgreSQL/SQLite branches.

## 3. Frontend inventory (verified)

- 30 view components in `frontend/src/components/views/` covering every module in the product brief: Dashboard, AgentActivity, Intelligence, Requirements, Compliance, EvidenceLibrary, ProofLink, ProposalStudio, BidAudit, HumanApproval, FinancialBOQ, Risks, Deadlines, Opportunities, ProcurementSources, Amendments, MarketIntelligence, CompetitorBenchmarks, BidLearning, Portfolio, WorkflowHistory, SwitchWarRoom, OrgProfile, TeamPermissions, Settings, plus Analytics, BidStrategy, Deliverables, KnowledgeLibrary, TenderMonitoring.
- `frontend/src/api/client.ts` — centralised `apiRequest` wrapper over `fetch` with `/api/v1` base.
- `frontend/src/types/` — TypeScript contracts.
- React 18.3 + Vite 5 + Tailwind 3.4 + lucide-react.
- App.tsx authenticates through `/auth/me`, `/auth/login`, `/auth/register` — real API, no fabricated session (verified by source read).

## 4. Infrastructure inventory (verified)

- `docker-compose.yml` — 3 services (postgres:16-alpine, backend multi-stage, frontend/nginx), named volumes for data + storage, bridge network, healthchecks, required-variable enforcement for `POSTGRES_PASSWORD` and `JWT_SECRET_KEY`.
- `backend/Dockerfile` — multi-stage, non-root user `tenderforge` (UID 1001), curl healthcheck, 4 workers.
- `docker/nginx.conf` — reverse proxies `/api/` to `backend:8000`, security headers, gzip, SPA fallback, 50 MB body limit.
- `docker-compose.dev.yml` — development variant (not audited in depth; low risk).
- CI: none present (no `.github/` directory) — gap recorded in technical debt register.

## 5. What genuinely works (verified by execution)

1. Full backend suite: **101 tests, 101 passed, 0 failed** (6.5 s).
2. Frontend: `npm ci` clean, `tsc` type check passes, production build succeeds (1540 modules, 370 KB JS).
3. Production startup guards (verified in this phase after fixes): missing/weak JWT secret, weak bcrypt, wildcard CORS, mock AI provider each abort startup with an actionable error.
4. Migration chain is linear and complete from `001` to `005`.

## 6. What is partially implemented or broken

See `HARDCODING_AUDIT.md`, `SECURITY_BASELINE_REPORT.md`, and `TECHNICAL_DEBT_REGISTER.md` for full findings. Headline items:

- **CRITICAL (fixed):** shipped default JWT secret; silent mock-connector fallback for unknown connector types; wildcard CORS in `.env.example`; database port published to all host interfaces in production Compose; machine-specific Python paths in `pyproject.toml`.
- **CRITICAL (Phase 3 scope):** 10 of 24 route modules accept unauthenticated requests (tenders, documents, evidence, compliance, proposals, prooflink, workflow, switch, portfolio-via-service, analytics partially) and several accept client-supplied `workspace_id`/`organization_id` without membership verification — the tenant-isolation gap is the largest outstanding defect.
- **MEDIUM:** no frontend lint/test scripts; no CI; no dependency lock for Python.

## 7. Assessment

The existing implementation is substantially real: a coherent service-oriented backend, a typed API envelope, a genuine configuration engine, working document processing, and 30 wired frontend views. It is not production-ready, primarily because core resource routes lack authentication and tenant enforcement, and because several insecure defaults shipped in configuration templates. The architecture is sound enough to strengthen in place — no rebuild required.
