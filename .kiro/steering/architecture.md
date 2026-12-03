---
inclusion: always
---

# TenderForge — Architecture Steering

Documents the architecture **as it exists today**. Planned items are explicitly marked PLANNED and are not to be described as implemented.

## Stack
- **Frontend:** React 18 + TypeScript 5.4, Vite 5, Tailwind 3.4. 30 view components under `frontend/src/components/views/`. Single API client `frontend/src/api/client.ts` (`apiRequest`, base `/api/v1`). No router; view switching in `App.tsx`. Dev proxy `/api` → `127.0.0.1:8000`.
- **Backend:** FastAPI, app factory `backend/app/main.py`, 24 routers under `backend/app/api/routes/`, Pydantic schemas, uniform `ResponseEnvelope` (success, status_code, message, data, errors, correlation_id, timestamp).
- **Database:** SQLAlchemy 2.0 ORM (`backend/app/infrastructure/database/models.py`, ~45 models), Alembic revisions `001`–`005` (`backend/alembic/versions/`). PostgreSQL in production; SQLite for dev/tests.
- **AI runtime:** provider factory `backend/app/infrastructure/ai/factory.py` — OpenAI-compatible adapter for openai/gemini/anthropic/ollama; deterministic `MockAIProvider` (dev/test only; production-rejected); `MissingConfigProvider` raises `AIConfigurationRequiredError`.
- **Agents:** definitions in `config/agents/*.yaml`, prompts in `config/agents/prompts/` and `config/prompts/`, runtime registry `backend/app/domain/agents/registry.py`.
- **Procurement connectors:** `backend/app/integrations/procurement/` — base (SSRF guardrails), manual import, OpenTender API, mock sandbox (dev only), registry (unknown types raise).
- **Config:** Pydantic-settings engine `backend/app/core/config.py` + 9 YAML policy files in `config/`.
- **Deployment:** Docker Compose — nginx frontend (only externally published service, port 80), backend (loopback-only publish), PostgreSQL (internal network only), named volumes for data and storage.

## Layering (backend)
`api/routes` (HTTP, validation, auth) → `api/schemas` (contracts) → `services` (business logic, transactions) → `domain` + `infrastructure` (models, parsers, storage, AI) → database. Routes must contain no business logic; services must not import FastAPI.

## Cross-cutting middleware
Correlation ID (ASGI, echoed in header + envelope), security headers (nosniff, DENY, referrer, permissions policy), CORS from validated origin list, centralised exception handlers for domain/validation/unhandled errors.

## Existing integrations
Switch room (real-time collaboration) via `backend/app/integrations/switch/` (contracts, interfaces, MCP-style tools). Local storage adapter under `backend/app/infrastructure/storage/`.

## Current known gaps (being closed in Phases 2–3)
- Default-deny authentication (PLANNED, Phase 3) — today 15 of 24 route modules lack auth dependencies.
- Tenant membership resolution (PLANNED, Phase 3).
- Background job execution for document processing (PLANNED, Phase 2+).
- CI, frontend tooling, Python lint/type-check (PLANNED, Phase 2).

## Deployment architecture
Production: `docker compose up` builds frontend (nginx serves static + proxies `/api/` to `backend:8000`), backend (uvicorn, 4 workers, non-root), PostgreSQL 16. Development: Vite dev server + `uvicorn backend.app.main:app --reload`, SQLite. Health: `GET /health`, `GET /health/ready`, `GET /health/live`.
