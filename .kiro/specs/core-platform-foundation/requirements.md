# Core Platform Foundation — Requirements

## 1. Overview
Strengthen the existing backend, frontend, configuration, dependency, and deployment infrastructure without duplicating or replacing working services. Covers: reproducible dependencies, quality tooling, CI, configuration hardening, observability, and background-processing foundations.

## 2. User Stories and Acceptance Criteria (EARS)

### US-01: Reproducible Python dependencies
**As a** developer, **I want** locked Python dependencies **so that** builds are reproducible across machines and CI.
- WHEN `pip install -r requirements.txt` is run on a clean machine THE SYSTEM SHALL install the exact same dependency set as CI.
- WHEN `requirements-dev.txt` is present THE SYSTEM SHALL separate test/lint tooling from runtime dependencies.
- WHEN a machine-specific path exists in project config THE SYSTEM SHALL reject or remove it (verified: `pyproject.toml` cleaned in Phase 0).

### US-02: Frontend quality tooling
**As a** developer, **I want** lint, type-check, and test scripts **so that** regressions are caught before review.
- WHEN `npm run lint` is executed THE SYSTEM SHALL run ESLint with a strict TypeScript config and report 0 errors on the current codebase (after any required code clean-up).
- WHEN `npm run test` is executed THE SYSTEM SHALL run Vitest unit tests for shared utilities and API client.
- WHEN `npm run build` is executed THE SYSTEM SHALL type-check and build with 0 errors.

### US-03: Backend quality tooling
**As a** developer, **I want** lint and type checks **so that** style and typing drift is caught.
- WHEN `ruff check backend` is executed THE SYSTEM SHALL report 0 errors (baseline clean or documented suppressions only).
- WHEN the test suite runs THE SYSTEM SHALL pass 101+ tests with 0 failures.

### US-04: Continuous integration
**As a** maintainer, **I want** a GitHub Actions pipeline **so that** every push is verified.
- WHEN a push lands on any branch THE SYSTEM SHALL run backend install, lint, tests and frontend install, type-check, lint, test, build.
- WHEN the pipeline completes THE SYSTEM SHALL NOT deploy to any environment automatically.
- WHEN a secret pattern is detected in the diff THE SYSTEM SHALL fail the pipeline.

### US-05: Configuration hardening
**As an** operator, **I want** validated configuration profiles **so that** environments are explicit.
- WHEN `ENVIRONMENT=production` and any mandatory setting is missing or unsafe THE SYSTEM SHALL refuse to start with an actionable error (verified in Phase 0 for JWT secret, bcrypt, CORS, mock AI).
- WHEN configuration is loaded THE SYSTEM SHALL read every operational value from its single authoritative source with no duplicates.
- WHEN a code constant qualifies as a domain invariant THE SYSTEM SHALL define it once, document it, and test it.

### US-06: Observability
**As an** operator, **I want** health and readiness checks **so that** I can monitor the service.
- WHEN `GET /health/ready` is called THE SYSTEM SHALL verify database connectivity and storage availability and report status.
- WHEN any request is processed THE SYSTEM SHALL attach a correlation ID to logs and responses.
- WHEN logs are written THE SYSTEM SHALL NOT contain secrets or sensitive personal data.

### US-07: Background-processing foundation
**As a** system, **I want** durable job records for long-running work **so that** processing survives failures.
- WHEN a document is queued for processing THE SYSTEM SHALL create a durable job record with status, retries, and timestamps.
- WHEN a job fails THE SYSTEM SHALL record the error and apply a bounded retry policy.
- WHEN Redis or another broker is proposed THE SYSTEM SHALL justify the requirement in documentation before introduction.

## 3. Non-functional requirements
- No existing business functionality broken (regression: full backend suite green).
- No silent mock fallback anywhere.
- No machine-specific paths.
- No destructive database changes.
