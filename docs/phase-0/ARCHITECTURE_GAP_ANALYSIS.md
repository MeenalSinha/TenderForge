# Phase 0 — Architecture Gap Analysis

**Date:** 2026-03-12

## 1. What exists and is structurally sound

1. **Layered backend** — routes → services → infrastructure/domain, with a clean dependency direction. Schemas (Pydantic) and response envelopes are consistent.
2. **Central configuration engine** — env + YAML with typed accessors; production validation present (and strengthened in Phase 0).
3. **Multi-agent framework** — five agents in YAML with a runtime registry; AI provider abstraction with an explicit "not configured" failure mode.
4. **Evidence/ProofLink model** — organisation-scoped evidence, hashes, contradiction detection, claim lineage.
5. **Database** — tenant columns with FK cascades and composite indexes; linear migration chain.
6. **Frontend** — 30 views, typed API client, no fabricated production data except two LOW findings.
7. **Ingress** — nginx reverse proxy as the single exposed service.

## 2. Gaps, by architectural dimension

### 2.1 Security architecture
- **Authentication is opt-in per route instead of default-on.** The architecture permits routes without the auth dependency; 15 of 24 modules use that freedom. The correct architecture is default-deny with an explicit public allow-list (health, login).
- **Authorization identity is not resolved to membership.** JWT claims carry `org_id`, but nothing verifies the user belongs to that organisation at request time; tenant filtering trusts the claim and client parameters.
- **The RBAC engine has a config kill-switch** (`rbac.enabled: false` returns "Admin") — a policy bypass disguised as configuration.

### 2.2 Transaction and job architecture
- All processing (document parsing, AI extraction, connector syncs) runs synchronously in the request thread. Long documents block the worker. There is no job table for retry/idempotency beyond `ProcessingJob` (which is written but not executed by a worker).

### 2.3 Configuration architecture
- Good bones, but a handful of operational values are still code constants (`pool_recycle=1800`, magic-signature table, `ensure_default_workspace` auto-creation), and the RBAC policy lives in YAML while enforcement semantics live in code — the split needs a documented contract.

### 2.4 Frontend architecture
- Single `App.tsx` orchestrating everything (view switching, auth state, data loading). Works at this scale, but there is no router, no error boundary, no shared query layer. Growth risk, not a defect.

### 2.5 Quality architecture
- No linting, type checking, or tests on the frontend; no Python lint/type-check CI; no CI at all. The backend test suite is real (101 tests) but runs only locally.

## 3. Prioritised remediation sequence

1. **Phase 3 (security-critical, do first):** default-deny authentication; membership resolution; per-route role floors; remove the RBAC kill-switch; rate-limit login; session/token lifecycle.
2. **Phase 2 (platform):** dependency locking; frontend tooling; CI; observability; background-job foundation for document processing.
3. **Phase 2–3 (frontend):** error boundary, API state layer, permission-aware navigation driven by server data.

## 4. Explicit non-gaps (avoid rework)

- Do not rebuild the envelope/response format — it is consistent and tested.
- Do not replace the configuration engine — strengthen it.
- Do not replace the connector registry — the fallback fix is sufficient.
- Do not rewrite the frontend framework choice — the gap list above is incremental.
