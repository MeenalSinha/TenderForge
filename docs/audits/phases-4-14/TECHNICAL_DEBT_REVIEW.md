# Technical Debt Review (Phases 4–14)

- `TD-12` (JWT deny-list): `ACCEPTED_WITH_DOCUMENTED_RISK`.
- `TD-15` (Pyright `Column[]` typing): `OPEN` (89 errors on Phase 13–14 files, ~439 repo-wide).
- `TD-19` (`requirements.txt` version ranges): `OPEN`.
- `TD-26` (Docker live build): `BLOCKED` (sandbox `Access is denied` on `.docker/config.json`).
- `TD-29` (Browser E2E): `BLOCKED` (no headless browser runtime in sandbox).
- `TD-30` (New): Frontend Vitest unit/component test suite not yet configured in `frontend/package.json`.
