---
inclusion: always
---

# TenderForge — Coding Standards

## Python (backend)

### Conventions
- Python 3.11+ syntax. Use `from __future__ import annotations` on every module.
- Type-annotate all function signatures and class attributes. No `Any` without a comment.
- Use `snake_case` for functions, variables, and module names; `PascalCase` for classes; `UPPER_SNAKE` for constants.
- Maximum line length 100 characters.
- Docstrings on every public class and function (one-line imperative summary + params where non-obvious).

### Module boundaries
- `api/routes` — HTTP only: validate input, call a service, return a `ResponseEnvelope`. No DB queries, no business logic.
- `services` — business logic and transaction boundaries. No FastAPI imports. Use `Session` from DI.
- `domain` — pure business models and rules. No infrastructure imports.
- `infrastructure` — ORM models, storage adapters, AI adapters. No FastAPI imports.
- Never import upward (infrastructure must not import services; services must not import routes).

### Error handling
- Raise domain exceptions (`backend/app/core/exceptions.py`) from services. Never swallow exceptions.
- Never return a success envelope for a failed operation.
- Do not expose internal stack traces or database errors in HTTP responses.
- Log at `warning` for expected failures (auth, validation); `error` with `exc_info=True` for unexpected.

### Dependencies
- All backend dependencies in `backend/requirements.txt` with pinned minimum versions.
- Separate runtime from dev/test dependencies (add a `[dev]` block or `requirements-dev.txt` in Phase 2).
- Never add a dependency without documenting the purpose.

### Database
- All queries through SQLAlchemy ORM. No raw SQL interpolation.
- Transaction boundary is the `get_db` session scope (one transaction per request).
- Tenant filters (`workspace_id ==` / `organization_id ==`) must appear on every query that touches tenant-owned data.

### Configuration
- All configurable values come from `settings` (Pydantic-settings) or YAML policy files.
- Never introduce a new hardcoded literal that varies by environment, tenant, or provider.
- Production startup must fail loudly when required secrets are absent.

## TypeScript (frontend)

### Conventions
- Strict TypeScript (`"strict": true` in tsconfig). No `any` without a comment.
- Use `PascalCase` for components and types; `camelCase` for functions and variables.
- Functional components only; no class components.
- One component per file; file name matches component name.

### API integration
- All API calls through `frontend/src/api/client.ts` (`apiRequest`). No direct `fetch` in components.
- Type every API response with a TypeScript interface from `frontend/src/types/`.
- Handle loading, error, and empty states explicitly in every data-fetching component.

### State and data
- All displayed data must come from API responses persisted in the database.
- No fabricated arrays of "demo" data in production components.
- Authentication state comes from the `/auth/me` API; never derive admin permissions from local state alone.

### Styling
- Tailwind utility classes only; no inline `style={}` for layout.
- Follow the existing dark navy/slate enterprise palette; do not introduce new colour tokens without updating `tailwind.config.js`.
- Accessibility: interactive elements must have `aria-label` or visible text; focus states must be visible.

## Git and review
- Commits must not include `.env`, secrets, or generated build artefacts.
- Branch names: `feat/`, `fix/`, `chore/`, `docs/`, `security/`.
- PR descriptions must state: what changed, what was tested, any backward-compatibility impact.
- Never lower a test assertion to make a build pass.

## Code review requirements
- Security-sensitive code (auth, tenant isolation, file upload) requires review by an agent with Security Auditor capability or a human reviewer before merge.
- Database migrations require a review against the existing schema before merge.
