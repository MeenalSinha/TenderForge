---
inclusion: always
---

# TenderForge — Testing Steering

## Principles
- Tests document and enforce real behaviour. Never lower an assertion to pass a test; never delete a failing test to green the build.
- Do not report unexecuted tests as passing. Do not use mock integrations to claim live external connectivity.
- Test isolation: every test must set up its own fixtures and clean up after itself. No shared mutable state between tests.
- Dynamically generated identities (UUIDs) in every test. No production user IDs, emails, or organisation IDs embedded in test code.

## Backend test types

### Unit tests (`tests/unit/`)
- Test a single service, domain model, or utility function in isolation.
- Use in-memory SQLite (`db_session` fixture from `tests/conftest.py`) for database-backed tests.
- Mock external AI calls with `MockAIProvider`; never make real AI network calls in unit tests.
- Target: every service method has at least one happy-path and one error-path test.

### API tests (`tests/api/`)
- Test route handlers via `TestClient` (FastAPI/Starlette), calling route functions directly with injected dependencies.
- Verify: correct status codes, envelope structure (`success`, `status_code`, `data`, `errors`), error messages.
- Do not call real external services.

### Integration tests (`tests/integration/`)
- Test multi-step workflows that span multiple services (e.g. document upload → extraction → compliance check).
- Use in-memory SQLite. Acceptable to use `MockAIProvider`.
- Verify end-to-end data consistency across the pipeline.

### Security tests (`tests/security/`)
- Test authentication failures: expired token, malformed token, missing token, revoked token.
- Test authorisation denials: insufficient role, cross-tenant access attempts (Phase 3+).
- Test IDOR: replacing resource IDs with IDs belonging to a different tenant.
- Test injection: path traversal in filenames, oversized payloads.
- Verify audit events are recorded for security-relevant operations.

### Migration tests (Phase 2+)
- Verify that each revision applies cleanly to a fresh database.
- Verify that `downgrade()` runs without error.
- Verify that existing records survive an `upgrade()` without data loss.

## Frontend test types (Phase 2 — gaps to close)
- TypeScript compilation is the current baseline (0 errors).
- **Unit/component tests**: Vitest + React Testing Library for each view component (not yet configured — TD-17).
- **API integration tests**: mock `apiRequest` and verify components render correct states (loading, data, error, empty).
- **Linting**: ESLint strict config (not yet configured — TD-16).

## Coverage gates
- Backend: establish a coverage baseline from the Phase 0 suite (101 tests) and increment it. Never commit a change that reduces coverage without an explicit documented reason.
- Do not use `# pragma: no cover` to hide untested security-critical paths.

## CI requirements (Phase 2)
- Backend pipeline: install → lint → type check → unit tests → integration tests → security tests → migration check.
- Frontend pipeline: install → type check → lint → unit tests → production build.
- CI must never deploy to production automatically.
- Secret scanning must run on every commit.

## Test data
- Fixtures generate synthetic but realistic data (PDF bytes from `tests/helpers.create_synthetic_pdf_bytes()`).
- Seed scripts (`scripts/seed_demo_data.py`) are for explicit demo environments only; they must never run automatically in production.
- No real tender documents, real organisation names, or real user credentials in the test suite.
