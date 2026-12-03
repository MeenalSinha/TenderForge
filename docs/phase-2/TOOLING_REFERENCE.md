# Tooling Reference — TenderForge Developer Commands

**Date:** 2025-01-26  
**Audience:** Developers, QA Engineers, Contributors  

---

## Overview

This document provides quick reference commands for all development tooling introduced in Phase 2: ruff, ESLint, Vitest, TypeScript, and pytest.

**Prerequisites:**
- Python 3.11+ with pip
- Node 20+ with npm
- Project dependencies installed

---

## Backend Tooling

### ruff — Linter and Formatter

#### Check for violations
```bash
ruff check backend
```
**Output:** List of errors with file, line, column, rule code, and description.

#### Auto-fix violations
```bash
ruff check backend --fix
```
**Warning:** Only fixes safe transformations (whitespace, unused imports, literal comparisons). Manual fixes required for B904 (raise-from), E741 (ambiguous names), F841 (unused variables).

#### Format code (Phase 3+, when ruff format is enabled)
```bash
ruff format backend
```
**Note:** Not yet configured; deferred to Phase 3. Use `--fix` for now.

#### Check a specific file
```bash
ruff check backend/app/services/document_service.py
```

#### Ignore specific rules (use sparingly)
```python
# ruff: noqa: E501
long_line = "This line exceeds 100 characters but it's okay because..."
```
**Convention:** Always add a comment explaining why the rule is disabled.

#### Configuration
- **File:** `pyproject.toml` → `[tool.ruff]`
- **Line length:** 100
- **Rules:** 50+ families (F, E, W, I, N, D, UP, YTT, ANN, ASYNC, S, BLE, B, A, COM, CPY, C4, DTZ, T10, DJ, EM, EXE, FA, ISC, ICN, LOG, G, INP, PIE, T20, PYI, PT, Q, RSE, RET, SLF, SLOT, SIM, TID, TCH, INT, ARG, PTH, TD, FIX, ERA, PD, PGH, PL, TRY, FLY, NPY, FAST, AIR, PERF, FURB, RUF)

#### Common rule codes
| Code | Description | Fix strategy |
|------|-------------|-------------|
| **F841** | Unused variable | Remove or prefix with `_` if intentional |
| **E501** | Line too long | Reformat or add `# ruff: noqa: E501` with reason |
| **B904** | Missing `from e` in raise | Add `from e` to preserve traceback |
| **E741** | Ambiguous variable name (`l`, `O`, `I`) | Rename to `line`, `obj`, `index` |
| **F601** | Duplicate dictionary key | Rename one key with semantic meaning |

### pytest — Unit and Integration Tests

#### Run all tests
```bash
python -m pytest tests
```

#### Run with verbose output
```bash
python -m pytest tests -v
```

#### Run quietly (summary only)
```bash
python -m pytest tests -q
```
**Output:** `101 passed in 8.42s` (baseline)

#### Run specific test file
```bash
python -m pytest tests/unit/test_bid_decision.py
```

#### Run specific test function
```bash
python -m pytest tests/unit/test_bid_decision.py::test_mandatory_fail_overrides_score -v
```

#### Run tests matching a keyword
```bash
python -m pytest tests -k "security" -v
```
**Example:** Runs all tests with "security" in their name or file path.

#### Run with coverage report (Phase 2+)
```bash
python -m pytest tests --cov=backend/app --cov-report=term-missing
```
**Note:** Requires `pytest-cov` from `requirements-dev.txt`.

#### Stop on first failure
```bash
python -m pytest tests -x
```

#### Run tests in parallel (Phase 3+, requires pytest-xdist)
```bash
python -m pytest tests -n auto
```

#### Configuration
- **File:** `pyproject.toml` → `[tool.pytest.ini_options]` (not yet created, uses defaults)
- **Test discovery:** `tests/` directory, files matching `test_*.py` or `*_test.py`

---

## Frontend Tooling

### TypeScript — Type Checking

#### Check all files
```bash
npx tsc --noEmit
```
**Output:** 0 errors (baseline). Reports type mismatches, missing properties, invalid assignments.

#### Watch mode (re-check on file save)
```bash
npx tsc --noEmit --watch
```

#### Check specific file
```bash
npx tsc --noEmit frontend/src/components/views/DocumentUploadView.tsx
```

#### Configuration
- **File:** `frontend/tsconfig.json`
- **Strict mode:** Enabled (`"strict": true`)
- **Target:** ES2020
- **JSX:** React

#### Common errors and fixes
| Error | Fix |
|-------|-----|
| `Type 'string' is not assignable to type 'number'` | Fix the type annotation or the value |
| `Property 'x' does not exist on type 'Y'` | Add the property to the interface or fix the access |
| `Argument of type 'X' is not assignable to parameter of type 'Y'` | Align function call with signature |
| `Object is possibly 'undefined'` | Add null check: `if (obj) { obj.prop }` or use optional chaining: `obj?.prop` |

### ESLint — Linting

#### Check all files
```bash
npm run lint
```
**Output:** 0 errors, 0 warnings (baseline).

#### Auto-fix violations
```bash
npm run lint -- --fix
```
**Note:** Fixes unused imports, missing semicolons, quote style. Manual fixes required for unused variables in complex destructuring.

#### Check specific file
```bash
npx eslint frontend/src/components/views/DocumentUploadView.tsx
```

#### Configuration
- **File:** `frontend/.eslintrc.cjs`
- **Parser:** `@typescript-eslint/parser`
- **Plugins:** `@typescript-eslint`, `react-hooks`, `react-refresh`
- **Rules:** Recommended + React 18.3 hooks + unused-vars strict

#### Common violations and fixes
| Violation | Fix |
|-----------|-----|
| `'IconName' is defined but never used` | Remove the import |
| `'prop' is assigned a value but never used` | Rename to `_prop` or remove from destructuring |
| `React Hook useEffect has a missing dependency` | Add the dependency to the array or disable with `// eslint-disable-next-line` + comment |
| `Fast refresh only works when a file only exports components` | Extract non-component exports to a separate file |

### Vitest — Unit Tests

#### Run all tests
```bash
npm test
```
**Output:** 6 passed (baseline from `frontend/src/api/client.test.ts`).

#### Run in watch mode (re-run on file save)
```bash
npm test -- --watch
```

#### Run with UI (browser-based test explorer)
```bash
npm run test:ui
```

#### Run with coverage
```bash
npm run test:coverage
```
**Output:** Coverage report in `frontend/coverage/`, HTML report in `coverage/index.html`.

#### Run specific test file
```bash
npx vitest run src/api/client.test.ts
```

#### Run tests matching a pattern
```bash
npx vitest run -t "handles 401"
```
**Example:** Runs only tests with "handles 401" in their name.

#### Configuration
- **File:** `frontend/vite.config.ts` → `test: { ... }`
- **Environment:** jsdom (simulates browser DOM)
- **Globals:** Enabled (no need to import `describe`, `it`, `expect`)

#### Writing a new test
```typescript
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MyComponent } from "./MyComponent";

describe("MyComponent", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading state", () => {
    render(<MyComponent isLoading={true} />);
    expect(screen.getByText("Loading...")).toBeInTheDocument();
  });

  it("renders data when loaded", () => {
    render(<MyComponent data={{ name: "Test" }} />);
    expect(screen.getByText("Test")).toBeInTheDocument();
  });

  it("renders error state", () => {
    render(<MyComponent error="Failed to load" />);
    expect(screen.getByText(/Failed to load/)).toBeInTheDocument();
  });
});
```

### Vite — Build Tool

#### Development server
```bash
npm run dev
```
**Output:** Dev server at `http://localhost:5173`, hot reload enabled.

#### Production build
```bash
npm run build
```
**Output:** Optimized bundle in `frontend/dist/`, ~370 KB JS (90 KB gzip).

#### Preview production build locally
```bash
npm run preview
```
**Output:** Server at `http://localhost:4173` serving the `dist/` build.

#### Analyze bundle size
```bash
npx vite-bundle-visualizer
```
**Note:** Requires `rollup-plugin-visualizer` (Phase 3+).

---

## Combined Workflows

### Pre-Commit Checklist (Local)
```bash
# Backend
ruff check backend --fix
python -m pytest tests -q

# Frontend
cd frontend
npx tsc --noEmit
npm run lint -- --fix
npm test
npm run build
```
**Expected:** 0 errors across all commands.

### Pre-Push Checklist (Matches CI)
```bash
# Backend (from project root)
ruff check backend
python -m pytest tests

# Frontend (from frontend/)
npx tsc --noEmit
npm run lint
npm run build
npm test
```
**Expected:** Identical output to CI workflow.

### Full Validation (Mimics CI Exactly)
```bash
# Backend
pip install -r backend/requirements.txt -r backend/requirements-dev.txt
ruff check backend
python -m pytest tests

# Frontend
npm ci  # Clean install from lockfile
npx tsc --noEmit
npm run lint
npm run build
npm test
```

---

## IDE Integration

### Visual Studio Code

#### Recommended Extensions
1. **Python** (`ms-python.python`) — pytest runner, linting
2. **Ruff** (`charliermarsh.ruff`) — real-time linting
3. **ESLint** (`dbaeumer.vscode-eslint`) — real-time linting
4. **Vitest** (`vitest.explorer`) — test runner UI

#### Workspace Settings (`.vscode/settings.json`)
```json
{
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": ["tests"],
  "eslint.validate": ["typescript", "typescriptreact"],
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": true,
    "source.organizeImports": true
  },
  "typescript.tsdk": "frontend/node_modules/typescript/lib"
}
```

### PyCharm / IntelliJ IDEA

#### Enable ruff
1. Settings → Tools → External Tools → Add
2. Name: `ruff`, Program: `ruff`, Arguments: `check $FilePath$`, Working directory: `$ProjectFileDir$`
3. Assign keyboard shortcut (e.g., `Ctrl+Alt+R`)

#### Enable pytest
1. Settings → Tools → Python Integrated Tools → Testing → pytest
2. Run configurations auto-discovered from `tests/` directory

---

## Troubleshooting

### "ruff: command not found"
**Fix:** Install dev dependencies:
```bash
pip install -r backend/requirements-dev.txt
```

### "npm test" fails with "fetch is not defined"
**Fix:** Already resolved in Phase 2 with `getGlobal()` helper. If recurs:
1. Verify `frontend/vite.config.ts` has `environment: "jsdom"`
2. Check test uses `globalThis.fetch` not `global.fetch`

### pytest imports fail
**Fix:** Ensure `backend/` is in `PYTHONPATH`:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"  # Linux/macOS
$env:PYTHONPATH="$env:PYTHONPATH;$(pwd)"   # PowerShell
```

### ESLint "unable to resolve path to module"
**Fix:** Verify `frontend/tsconfig.json` `paths` matches Vite alias config. Restart ESLint server:
```bash
# VS Code: Cmd/Ctrl+Shift+P → "ESLint: Restart ESLint Server"
```

### TypeScript "Cannot find module 'X'"
**Fix:** Re-install dependencies:
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

---

## Performance Tips

### Speed up pytest
```bash
# Run only modified test files (manual)
pytest tests/unit/test_modified_service.py

# Use pytest-xdist for parallel execution (Phase 3+)
pytest tests -n auto
```

### Speed up ruff
```bash
# Ruff is already fast (~1s for 156 files). No optimization needed.
```

### Speed up Vitest
```bash
# Run tests in parallel (default)
npm test

# Run only changed tests (watch mode)
npm test -- --watch
```

### Speed up TypeScript
```bash
# Use incremental compilation (enabled by default in tsconfig.json)
npx tsc --noEmit --incremental
```

---

## References

- **ruff:** https://docs.astral.sh/ruff/
- **pytest:** https://docs.pytest.org/en/stable/
- **TypeScript:** https://www.typescriptlang.org/docs/
- **ESLint:** https://eslint.org/docs/latest/
- **Vitest:** https://vitest.dev/guide/
- **Vite:** https://vite.dev/guide/

---

**Guide prepared by:** Kiro Platform Team  
**Last updated:** 2025-01-26 (Phase 2)
