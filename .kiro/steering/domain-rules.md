---
inclusion: always
---

# TenderForge — Domain Rules

Business invariants that the application must enforce. Implemented invariants are verified by the test suite. Future invariants are marked PLANNED and must not be described as working.

## Implemented and tested invariants

### DR-01 — Mandatory eligibility cannot be compensated
A tender requirement classified `mandatory` must produce a FAIL gate in bid evaluation regardless of the optional scoring total. `bid_decision_service.py` enforces this; covered by `tests/unit/test_bid_decision.py`.

### DR-02 — Missing evidence must never be fabricated
When AI analysis cannot locate supporting evidence, the intelligence extraction returns `ai_configuration_required` or an explicit empty result. `MissingConfigProvider` raises `AIConfigurationRequiredError`; `MockAIProvider` returns deterministic synthetic results only in development. No code path silently invents evidence for a production request.

### DR-03 — Proposal claims must have traceable sources
`ClaimLineage` records (models.py) link each proposal claim to its supporting evidence records. `AdvancedProofLinkService` can detect contradictions between evidence items and proposal claims.

### DR-04 — Financial calculations use Decimal
All BOQ, tax, margin, and pricing scenario arithmetic uses Python `Decimal`. Float arithmetic is prohibited in `financial_service.py`. Covered by `tests/unit/test_financial_service.py`.

### DR-05 — AI agents cannot independently authorise bid submission
No agent route or service method submits a bid or records an approval without a `HumanApproval` record with `approved_by` populated. `approval_service.py` enforces the two-step (request → human sign-off) flow.

### DR-06 — Critical amendments must trigger review
`AmendmentService` flags amendments by materiality score. A material amendment sets `invalidates_approvals=True` on linked `HumanApproval` records. Covered by `tests/unit/test_amendment_intelligence.py`.

### DR-07 — Relevant proposal mutations invalidate existing approvals
Any service that modifies a `Proposal` in a substantive way (new revision, re-analysis, re-draft) must check and invalidate pending approvals. `proposal_service.py` and `proposal_revision_service.py` implement this.

### DR-08 — Tender decisions preserve supporting evidence
`BidEvaluation` records carry the full reasoning payload at decision time. Evidence links are captured by `EvidenceRequirementLink`; they are not cascaded away if evidence is updated.

### DR-09 — Business records respect organisation boundaries
Every tenant-owned model carries `organization_id` or `workspace_id` FK. Service-layer queries filter by the caller's organisation context. (Enforcement gap noted: Phase 3 will resolve the missing authentication on routes — DR-09 holds in the data layer but is not yet enforced at the API boundary for all routes.)

## PLANNED invariants (Phase 3+)

### DR-10 — Authenticated identity drives all resource access (PLANNED)
Every resource endpoint will derive the caller's identity from the verified JWT, resolve their organisation membership from the database, and apply that membership as a filter. Client-supplied `workspace_id` and `organization_id` parameters will be validated against resolved membership, not trusted directly.

### DR-11 — Invitation tokens are single-use and time-limited (PLANNED)
Invitation tokens will be cryptographically generated, stored only as a secure digest, and invalidated on first use or expiry.

### DR-12 — Approval invalidation propagates to downstream workflow (PLANNED)
When an amendment or mutation invalidates an approval, the workflow state must transition to a pending-re-review state and notify all required approvers.
