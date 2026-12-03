# Kiro Spec-Driven Development Workflow

## Overview

TenderForge uses Kiro's spec-driven workflow for every new feature. Specifications live in `.kiro/specs/<name>/` and contain three files: `requirements.md`, `design.md`, `tasks.md`. Kiro's IDE runs the spec gated workflow; tasks execute with the dependency graph (independent tasks run in parallel waves).

## Workflow steps

```
Feature request
      ↓
1. REQUIREMENTS (requirements.md)
   - User stories in EARS notation: WHEN [condition] THE SYSTEM SHALL [behavior]
   - Acceptance criteria are testable and unambiguous
   - Gate: human review before proceeding
      ↓
2. DESIGN (design.md)
   - Architecture, component changes, data model, error handling, testing strategy
   - Maps to the actual existing codebase (architecture.md steering)
   - Gate: human review before proceeding
      ↓
3. TASKS (tasks.md)
   - Discrete, trackable tasks with checkboxes
   - Independent tasks run concurrently; sequential tasks chain
   - Each task references the responsible custom agent
      ↓
4. IMPLEMENTATION
   - Backend changes: backend-engineer agent
   - Frontend changes: frontend-engineer agent
   - Security-sensitive: security-auditor review first
      ↓
5. TESTING
   - qa-engineer agent runs the suite and verifies acceptance criteria
   - Minimum: pre-existing tests still pass; new tests for new behaviour
      ↓
6. SECURITY REVIEW (for auth/tenant/file changes)
   - security-auditor produces a threat-based report
   - Blocking findings must be resolved before merge
      ↓
7. ACCEPTANCE VERIFICATION
   - Each acceptance criterion in requirements.md checked against test output
   - [x] status set in tasks.md only when verified
```

## Active specifications

| Spec | Phase | Status |
|---|---|---|
| core-platform-foundation | 2 | Ready — tasks not started |
| enterprise-identity-security | 3 | Ready — blocked on Phase 2 tooling baseline |

## Conventions

- Spec directories are named `kebab-case`.
- Tasks use `[x]` / `[ ]` / `[!]` / `[~]` status.
- Never mark a task `[x]` without evidence of completion (test output, build result).
- Completed specs are retained in `.kiro/specs/` for reference — do not delete.
