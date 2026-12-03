# Kiro Agents Reference

Five custom agents live in `.kiro/agents/`. Each is a Markdown file with YAML front-matter (name, description, model, tools, resources, permissions) and a prompt body that acts as the system prompt.

## Agent inventory

### 1. architecture-auditor
- **Purpose:** Audits module structure, dependencies, configuration design, and database integrity.
- **Tools:** `read`, `shell` (allow-listed read-only commands: python, grep, find, ruff, alembic inspection).
- **Resources:** architecture.md, coding-standards.md, configuration.md, database.md steering.
- **Writes files:** No. Produces reports only.
- **When to use:** "Review the architecture of X", "Check for circular dependencies", "Audit the configuration design".

### 2. backend-engineer
- **Purpose:** Implements FastAPI features, maintains service boundaries, writes Alembic migrations, strengthens exception handling.
- **Tools:** `read`, `write`, `shell` (python, pip install, pytest, ruff, alembic, git status/diff).
- **Resources:** architecture.md, coding-standards.md, database.md, configuration.md, security.md steering.
- **Writes files:** Yes.
- **Cannot:** push, reset, run docker, weaken tests.
- **When to use:** backend feature work, migration writing, API contract changes.

### 3. frontend-engineer
- **Purpose:** Improves React components, maintains typed API client, builds reusable UI, improves accessibility.
- **Tools:** `read`, `write`, `shell` (npm run, npx, node, git status/diff).
- **Resources:** frontend-design.md, coding-standards.md, architecture.md steering.
- **Writes files:** Yes.
- **Cannot:** push, reset, add undocumented dependencies, introduce fabricated data.
- **When to use:** component work, API client changes, UI improvements.

### 4. security-auditor
- **Purpose:** Inspects authentication, authorization, tenant isolation, secret handling, upload security, injection defences.
- **Tools:** `read`, `shell` (python, pytest, grep).
- **Resources:** security.md, coding-standards.md, architecture.md steering.
- **Writes files:** No. Produces threat-oriented reports.
- **When to use:** security reviews, IDOR analysis, reviewing auth/tenant code changes.

### 5. qa-engineer
- **Purpose:** Analyses regression risk, creates tests, runs suites, verifies acceptance criteria, detects coverage gaps.
- **Tools:** `read`, `write`, `shell` (python, pytest, npm run test/lint/build, coverage).
- **Resources:** testing.md, coding-standards.md, architecture.md steering.
- **Writes files:** Yes (test files).
- **Cannot:** push, install dependencies, delete failing tests, claim unexecuted tests pass.
- **When to use:** writing tests, running the suite, verifying specs, assessing coverage.

## Permission model

All agents use allow-listed shell rules; the default for unlisted commands is deny. File-writing is denied for the two auditor agents (architecture-auditor, security-auditor) so their reports cannot accidentally modify production code. No agent may push to git, reset history, or run docker.

## Agent dispatch by phase

| Phase | Primary agents |
|---|---|
| Phase 0-style audits | architecture-auditor, security-auditor |
| Phase 2 (platform) | backend-engineer, frontend-engineer, qa-engineer |
| Phase 3 (identity/security) | backend-engineer, security-auditor, qa-engineer, frontend-engineer |
