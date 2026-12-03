# Backend Test Report (Phases 4–14)

- `.venv\Scripts\python.exe -m pytest tests -q`: `169 passed` (Windows interpreter teardown exits `-1073741816` after reporting all 169 passing).
- `.venv\Scripts\python.exe -m ruff check backend tests/security/test_phases_4_14_master_audit.py`: `All checks passed!` (`RUFF_EXIT=0`).
