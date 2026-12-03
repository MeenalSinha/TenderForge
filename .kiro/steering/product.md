---
inclusion: always
---

# TenderForge — Product Steering

## Vision
TenderForge is an enterprise-grade, AI-powered procurement intelligence and tender management SaaS. Tagline: **From Tender to Trustworthy Proposal**. It helps organisations discover, analyse, qualify, and respond to public tenders and corporate RFPs with traceable evidence and auditable approvals.

## Target customers
1. Bid teams in SMEs and mid-market firms responding to government tenders.
2. Enterprise proposal / capture teams handling public procurement and corporate RFPs.
3. Consultancies producing compliant, evidence-backed proposals on behalf of clients.

## Primary problems solved
1. Long, multi-file tender documents are hard to read and qualify against.
2. Mandatory eligibility requirements are overlooked.
3. Organisational evidence and certifications are scattered and go stale.
4. Compliance verification is manual and inconsistent.
5. Proposal preparation takes too long and cites unsupported statements.
6. Financial schedules (BOQ, tax, margin) require exact decimal arithmetic.
7. Amendments and corrigenda invalidate completed work silently.
8. Decisions and approvals must remain auditable.

## Product modules
- **Document Intelligence** — PDF/DOCX/TXT/CSV/XLSX ingestion, segmentation, extraction, traceability.
- **Multi-Agent Intelligence** — Tender Analyst, Compliance Officer, Evidence Researcher, Proposal Architect, Bid Auditor (defined in `config/agents/`).
- **Evidence & ProofLink** — evidence repository, freshness, hashes, claim lineage, contradiction detection.
- **Bid Intelligence** — eligibility gates, bid/no-bid, matching, explainability.
- **Proposal Engineering** — drafting, criteria optimisation, revisions, approvals, exports.
- **Financial Intelligence** — BOQ, Decimal arithmetic, scenarios, exports.
- **Risk & Amendment Intelligence** — registry, 5×5 matrix, monitoring, corrigendum detection, approval invalidation.
- **Enterprise Collaboration** — organisations, workspaces, RBAC, audit, Switch room integration.

## Core business lifecycle
DISCOVER → ANALYSE → EVALUATE ELIGIBILITY → ASSESS COMPLIANCE → IDENTIFY EVIDENCE → PREPARE PROPOSAL → REVIEW AND APPROVE → FINALISE BID → SUBMIT WITH HUMAN AUTHORISATION → TRACK OUTCOME → LEARN FROM RESULTS.

## Product boundaries
- TenderForge **prepares and audits** bids; it never submits them. Submission always requires explicit human authorisation.
- AI agents never authorise anything; they propose, analyse, and flag.
- TenderForge is not a general document store; it is scoped to procurement documents and organisational evidence.
- No feature may fabricate evidence, intelligence, or compliance status.

## UX principles
- Enterprise SaaS aesthetic: dense data, calm palette, no emoji, no marketing copy in-app.
- Every important action gives clear feedback (success, failure, pending).
- Explainability is a first-class UI concern: scores, verdicts, and recommendations must expose their inputs.
- Empty and error states are designed, not accidental.

## Long-term direction
Production-grade multi-tenant platform with live procurement connectors, full audit trails, and continuous bid-outcome learning. Phases 0–3 (audited, Kiro foundation, core platform, identity/security) precede later capability phases.
