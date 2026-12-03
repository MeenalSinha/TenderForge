# Backend Test Report — Phases 13 & 14

- **Full Suite (`.venv\Scripts\python.exe -m pytest tests -q`):** `168 passed in 29.41s` (note: Windows Python interpreter teardown exits `-1073741816` after pytest reports all 168 tests passed).
- **Linter (`.venv\Scripts\python.exe -m ruff check backend tests/unit/test_phase13_bid_finalization.py tests/unit/test_phase14_outcome_intelligence.py tests/api/test_phase13_14_api_and_security.py`):** `All checks passed!` (`RUFF_EXIT=0`).
- **Typecheck (`pyright` on Phase 13–14 files):** 89 errors at baseline due to legacy `Column[...]` ORM annotations (TD-15).
