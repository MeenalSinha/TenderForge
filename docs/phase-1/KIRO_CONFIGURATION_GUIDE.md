# Kiro Configuration Guide

Explains the structure and format of every `.kiro/` artifact in this repository so future maintainers can extend the foundation correctly.

## Directory layout

```
.kiro/
├── steering/    # Markdown rules, auto-loaded every session
├── agents/      # Custom agents (Markdown + YAML front-matter)
├── hooks/       # v1 JSON hook files, auto-activated
├── specs/       # Spec-driven development artifacts
└── settings/    # Reserved for project-level MCP config (mcp.json) — none defined yet
```

## Steering (`steering/*.md`)

- Plain Markdown; optional YAML front-matter at the top of the file.
- Inclusion modes:
  - `inclusion: always` (default) — loaded into every interaction.
  - `inclusion: fileMatch` + `fileMatchPattern: "backend/app/api/**/*.py"` — loaded when matching files are touched.
  - `inclusion: manual` — referenced on demand with `#file-name`.
- All nine current documents use `inclusion: always` because they govern universal policy.
- Adding a new steering file: create `steering/<name>.md`, set the inclusion mode, keep it grounded in the actual codebase.

## Agents (`agents/*.md`)

- Markdown file; the filename (minus extension) is the agent name.
- YAML front-matter fields in use: `name`, `description` (used for agent discovery), `model`, `tools` (list), `resources` (steering files the agent receives), `permissions.rules` (allow-listed shell patterns with a default deny).
- The Markdown body is the agent's system prompt.
- Limitations are stated in the prompt body (file-write denial is additionally enforced via permission rules for auditor agents).

## Hooks (`hooks/*.json`)

- Standalone JSON files, v1 schema, activated at session start.
- Triggers are PascalCase: `PostFileSave`, `AgentStop`, `SessionStart`, `PromptSubmit`, etc.
- `matcher` is a regex applied to the file path for file triggers.
- `action.type`: `"command"` (shell command; event JSON arrives on stdin) or `"agent"` (prompt injected into the conversation).
- `timeout` is in seconds; `enabled: false` disables without deleting.

## Specs (`specs/<name>/`)

- Each spec directory contains `requirements.md` (user stories with EARS acceptance criteria), `design.md`, `tasks.md`.
- Create new specs through the Kiro IDE Specs panel (or copy an existing spec directory and edit).
- Tasks use `[x]` / `[ ]` / `[~]` / `[!]` status markers.

## Settings (`settings/`)

- Project-scope MCP servers would live in `.kiro/settings/mcp.json` (not defined for this project yet; none required).
- No other project-level settings file is recognized; IDE toggles live in the IDE settings UI.

## Version control

- Everything under `.kiro/` is committed to the repository (no gitignore entry).
- `.kiro` must never contain secrets, tokens, or machine-specific absolute paths.
- When adding hook or agent files, run a review to ensure permissions are least-privilege.
