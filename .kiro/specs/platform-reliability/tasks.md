# Tasks — Phase 18: Platform Reliability

- [ ] Implement `OperationsService` (`TenantTTLCache`, operational summary, checksummed backup + isolated restore verification).
- [ ] Implement `backend/app/api/routes/operations.py` and register in `routes/__init__.py` & `main.py`.
- [ ] Add `tests/unit/test_phase18_19_reliability_release.py` covering cache isolation, backup/restore verification, and release preflight.
