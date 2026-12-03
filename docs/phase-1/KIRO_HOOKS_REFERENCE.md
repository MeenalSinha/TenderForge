# Kiro Hooks Reference

Six hooks live in `.kiro/hooks/` as standalone JSON files using the v1 schema. They activate automatically at session start.

## Hook inventory

| File | Trigger | Matcher | Action | Timeout |
|---|---|---|---|---|
| backend-save.json | PostFileSave | `backend/.*\.py$` | agent prompt (ruff + tenant/layering checks) | 60 s |
| frontend-save.json | PostFileSave | `frontend/src/.*\.(ts\|tsx)$` | agent prompt (build + fabricated-data + apiRequest checks) | 90 s |
| migration-safety.json | PostFileSave | `backend/alembic/versions/.*\.py$` | agent prompt (chain integrity, released-revision protection, upgrade/downgrade presence) | 90 s |
| security-sensitive.json | PostFileSave | auth/rbac/security service and route files | command: `python -m pytest tests/security -q --no-header` | 120 s |
| task-complete.json | AgentStop | — | agent prompt (verify full suite, compare to 101-test baseline, flag regressions) | 120 s |
| prompt-context.json | SessionStart | — | agent prompt (reconfirm steering and no-fabrication policy) | default |

## Design decisions

1. **Agent-prompt hooks for analysis, command hooks for execution.** Code-quality analysis (ruff findings, fabricated-data detection) needs reasoning, so it runs as an agent prompt. Security test execution is deterministic, so it runs as a command.
2. **Scoped matchers.** Backend hooks fire only on backend paths; frontend hooks only on frontend paths. No hook runs on every save.
3. **No destructive actions.** No hook runs git commits, deploys, or cleanup commands.
4. **Bounded timeouts.** Every command/agent action has a timeout to prevent runaway checks.
5. **The security-sensitive hook runs the security suite on every auth-code change** — the cheapest reliable regression signal for the most dangerous part of the codebase.

## Avoided anti-patterns

Per the steering requirements, these are intentionally absent:
- Recursive hooks (a hook triggering another hook).
- Full-suite execution on every file save (only the security subset runs on security files).
- Automatic git commits or pushes.
- Automatic deployments.
- Secret exposure in hook output.
- Destructive cleanup commands.
