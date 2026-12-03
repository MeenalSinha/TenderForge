# Requirements — Phase 19: Production Release Engineering, Deployment & Operational Readiness

1. Production configuration preflight validator checking secrets, CORS, environment mode, and storage settings.
2. Reproducible dependency & CI quality gate workflow covering backend pytest/ruff, frontend Vitest/ESLint/tsc/vite build, and Alembic migration check.
3. Admin-only operational readiness endpoint & `OperationalReadinessView.tsx` UI.
4. Frontend Vitest component/render tests for Phase 13 & 14 views (`BidReadinessView.tsx`, `BidOutcomeWorkspaceView.tsx`).
5. Honest container/deployment verification status (live Docker daemon documented as `BLOCKED` if unavailable in sandbox).
