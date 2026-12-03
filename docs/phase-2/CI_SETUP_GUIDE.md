# CI Setup Guide — TenderForge GitHub Actions

**Date:** 2025-01-26  
**Audience:** DevOps, Platform Engineers, Contributors  

---

## Overview

TenderForge uses **GitHub Actions** for continuous integration. The workflow runs on every push and pull request, enforcing code quality gates before merge.

**Workflow file:** `.github/workflows/ci.yml`

**Jobs:**
1. **Backend** — Python 3.11 + 3.12 × ruff + pytest
2. **Frontend** — Node 18 + 20 + 22 × TypeScript + ESLint + build + Vitest
3. **Security** — gitleaks secret scanning

All jobs run in parallel. A failure in any job blocks the merge.

---

## Workflow Structure

### Triggers
```yaml
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]
```

The workflow runs on:
- Direct pushes to `main` or `develop`
- All pull requests targeting `main` or `develop`

### Job 1: Backend

**Matrix strategy:**
- Python: `["3.11", "3.12"]`
- OS: `ubuntu-latest`
- **Total combinations:** 2

**Steps:**
1. **Checkout** — `actions/checkout@v4`
2. **Setup Python** — `actions/setup-python@v5` with version from matrix
3. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r backend/requirements.txt
   pip install -r backend/requirements-dev.txt
   ```
4. **Lint** — `ruff check backend` (exit on first error)
5. **Test** — `pytest tests` (exit on first failure)

**Success criteria:**
- 0 ruff errors
- 101/101 pytest tests pass

### Job 2: Frontend

**Matrix strategy:**
- Node: `["18.x", "20.x", "22.x"]`
- OS: `ubuntu-latest`
- **Total combinations:** 3

**Steps:**
1. **Checkout** — `actions/checkout@v4`
2. **Setup Node** — `actions/setup-node@v4` with version from matrix + npm cache
3. **Install dependencies** — `npm ci` (clean install from lockfile)
4. **Type check** — `npx tsc --noEmit` (verify TypeScript compilation)
5. **Lint** — `npm run lint` (ESLint strict mode)
6. **Build** — `npm run build` (Vite production build)
7. **Test** — `npm test` (Vitest unit tests)

**Success criteria:**
- 0 TypeScript errors
- 0 ESLint errors/warnings
- Build succeeds, bundle <500 KB
- 6/6 Vitest tests pass

### Job 3: Security — Secret Scanning

**Tool:** `gitleaks/gitleaks-action@v2`

**Purpose:**
- Scan entire git history for accidentally committed secrets
- Block merges if credentials, API keys, or private keys detected

**Configuration:**
- Uses gitleaks default ruleset (covers AWS keys, GCP, Azure, JWT, RSA, SSH, database URLs)
- Runs on every commit in the push/PR

**Success criteria:**
- 0 leaks detected

---

## Running Locally (Pre-Push Validation)

### Backend Pre-Push
```bash
# Navigate to project root
cd c:/Users/Meenal\ Sinha/Downloads/TenderForge-1

# Lint
ruff check backend

# Test
python -m pytest tests -q

# Expected: 0 errors, 101 passed
```

### Frontend Pre-Push
```bash
# Navigate to frontend directory
cd frontend

# Type check
npx tsc --noEmit

# Lint
npm run lint

# Build
npm run build

# Test
npm test

# Expected: 0 errors, 6 passed
```

### Secret Scan (Optional)
```bash
# Install gitleaks (one-time)
# Windows: choco install gitleaks
# macOS: brew install gitleaks
# Linux: download from https://github.com/gitleaks/gitleaks/releases

# Scan
gitleaks detect --source . --verbose

# Expected: no leaks found
```

---

## CI Failure Scenarios and Fixes

### Backend Job Fails

#### Scenario 1: ruff Errors
```
Error: Ruff found 5 errors
backend/app/services/example.py:42:5: F841 Local variable `result` is assigned to but never used
```

**Fix:**
```bash
# Auto-fix what you can
ruff check backend --fix

# Manually fix remaining (B904, E741, F841)
# Then re-run
ruff check backend
```

#### Scenario 2: pytest Failures
```
FAILED tests/unit/test_example.py::test_feature - AssertionError: ...
```

**Fix:**
1. Run the failing test locally: `pytest tests/unit/test_example.py::test_feature -v`
2. Debug the assertion or business logic
3. Never lower the assertion to make it pass — fix the code
4. Re-run full suite: `pytest tests`

#### Scenario 3: Dependency Installation Failure
```
ERROR: Could not find a version that satisfies the requirement some-package==1.2.3
```

**Fix:**
1. Verify `backend/requirements.txt` syntax
2. If adding a new dependency, pin the version: `some-package==1.2.3`
3. Test locally: `pip install -r backend/requirements.txt`

### Frontend Job Fails

#### Scenario 4: TypeScript Errors
```
error TS2322: Type 'string' is not assignable to type 'number'.
```

**Fix:**
1. Run `npx tsc --noEmit` locally to see full trace
2. Fix the type mismatch (do not use `any` or `@ts-ignore` without documenting why)
3. Re-run `npx tsc --noEmit`

#### Scenario 5: ESLint Errors
```
error  'IconName' is defined but never used  @typescript-eslint/no-unused-vars
```

**Fix:**
1. Remove the unused import: `import { IconName } from "lucide-react"` ❌
2. If the variable is intentionally unused (e.g., destructuring), prefix with `_`: `const { _userId, name } = props`
3. Re-run `npm run lint`

#### Scenario 6: Build Failures
```
✘ [ERROR] Could not resolve "some-module"
```

**Fix:**
1. Verify the module exists: `npm list some-module`
2. If missing: `npm install some-module`
3. If typo in import: fix the import path
4. Re-run `npm run build`

#### Scenario 7: Vitest Failures
```
 FAIL  src/api/client.test.ts > apiRequest > handles 401 by logging out
AssertionError: expected "spy" to be called with arguments: [ '/login' ]
```

**Fix:**
1. Run the test locally: `npm test` (watch mode helps)
2. Inspect the mock setup (ensure `window.location.href` is mocked)
3. Fix the assertion or the implementation
4. Re-run `npm test`

### Security Job Fails

#### Scenario 8: Gitleaks Detects Secret
```
Finding:   generic-api-key
Secret:    sk-1234567890abcdef...
File:      backend/.env.example
Line:      5
```

**Fix:**
1. **If the secret is real:** Revoke it immediately (rotate API keys, change passwords)
2. Remove the secret from history:
   ```bash
   # Option A: Remove from latest commit
   git reset HEAD~1
   git add .
   git commit -m "Remove secret"
   
   # Option B: Rewrite history (dangerous, coordinate with team)
   git filter-branch --force --index-filter \
     'git rm --cached --ignore-unmatch path/to/file' \
     --prune-empty --tag-name-filter cat -- --all
   ```
3. **If the secret is a placeholder:** Add it to `.gitleaksignore` or move it to `.env.example` with explicit `PLACEHOLDER_` prefix
4. Re-push

---

## Matrix Strategy Rationale

### Why Multiple Python Versions?
- **Python 3.11:** Current LTS, production default
- **Python 3.12:** Latest stable, prepares for future upgrade
- Catches version-specific syntax or dependency issues early

### Why Multiple Node Versions?
- **Node 18:** LTS (Maintenance), still widely deployed
- **Node 20:** Active LTS (default for most CI)
- **Node 22:** Current release, prepares for future Vite/TypeScript upgrades
- Ensures compatibility across developer machines and cloud environments

---

## Adding New Checks to CI

### Adding Backend Type Checker (mypy)

**Edit:** `.github/workflows/ci.yml` backend job, add step after ruff:
```yaml
- name: Type check with mypy
  run: mypy backend --strict
```

**Prerequisites:**
1. Add `mypy` to `backend/requirements-dev.txt`
2. Create `mypy.ini` or add `[tool.mypy]` to `pyproject.toml`
3. Ensure local run passes first

### Adding Frontend Coverage Gate

**Edit:** `.github/workflows/ci.yml` frontend job, replace `npm test` with:
```yaml
- name: Run tests with coverage
  run: npm run test:coverage
- name: Enforce coverage threshold
  run: |
    COVERAGE=$(jq '.total.lines.pct' coverage/coverage-summary.json)
    if (( $(echo "$COVERAGE < 80" | bc -l) )); then
      echo "Coverage $COVERAGE% is below 80% threshold"
      exit 1
    fi
```

**Prerequisites:**
1. Configure Vitest coverage in `vite.config.ts`
2. Add `jq` to CI environment (or use a coverage reporter action)

### Adding Security Audit (npm audit)

**Edit:** `.github/workflows/ci.yml`, add new job:
```yaml
npm-audit:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-node@v4
      with:
        node-version: '20.x'
    - run: npm ci
      working-directory: ./frontend
    - run: npm audit --audit-level=moderate
      working-directory: ./frontend
```

---

## Troubleshooting CI-Specific Issues

### Issue: CI Passes Locally but Fails in GitHub Actions

**Possible causes:**
1. **Dependency version mismatch** — local uses cached versions, CI installs fresh
   - Fix: Delete `node_modules` and `package-lock.json`, run `npm install`, re-test
2. **Environment variables** — CI lacks `.env` file
   - Fix: Add required env vars to GitHub Secrets, inject via `env:` in workflow
3. **File path case sensitivity** — Windows dev machine vs Linux CI
   - Fix: Ensure imports match exact file casing
4. **Timezone/locale differences** — tests with date logic
   - Fix: Mock time or use UTC explicitly

### Issue: CI Takes Too Long

**Current timing (expected):**
- Backend: ~2 minutes (install 1m, ruff 10s, pytest 1m)
- Frontend: ~3 minutes (install 1.5m, tsc 20s, lint 15s, build 30s, test 10s)
- Security: ~1 minute

**If slower:**
1. Enable npm caching (already configured: `cache: 'npm'`)
2. Enable pip caching: add `cache: 'pip'` to `actions/setup-python@v5`
3. Consider `pytest-xdist` for parallel test execution

---

## GitHub Secrets Required (None Currently)

**Current state:** No secrets required; all tests use in-memory SQLite and mock AI.

**When needed (Phase 3+):**
- `JWT_SECRET` for integration tests (generate ephemeral)
- `CODECOV_TOKEN` if enabling coverage reporting
- `DOCKER_HUB_TOKEN` if adding Docker build/push job

**How to add:**
1. Navigate to repo → Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Name: `SECRET_NAME`, Value: `...`
4. Reference in workflow: `${{ secrets.SECRET_NAME }}`

---

## Maintenance Checklist

**Monthly:**
- [ ] Review Dependabot alerts (Python + npm)
- [ ] Update action versions (`actions/checkout@v4` → `v5` when available)
- [ ] Verify matrix versions align with production (update if Python 3.13 or Node 24 released)

**Per Phase:**
- [ ] Add new linters/formatters to CI before enforcing locally
- [ ] Update coverage thresholds when baseline increases
- [ ] Archive old matrix versions when LTS ends

---

## References

- **GitHub Actions docs:** https://docs.github.com/en/actions
- **Gitleaks:** https://github.com/gitleaks/gitleaks
- **Ruff:** https://docs.astral.sh/ruff/
- **Vitest:** https://vitest.dev/
- **pytest:** https://docs.pytest.org/

---

**Guide prepared by:** Kiro Platform Team  
**Last updated:** 2025-01-26 (Phase 2)
