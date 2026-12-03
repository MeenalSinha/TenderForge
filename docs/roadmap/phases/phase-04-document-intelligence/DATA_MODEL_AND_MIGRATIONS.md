# Phase 4 — Data Model & Migrations

**Migration:** `007_phase4_document_intelligence.py` (down_revision: `006_phase3_identity_security`)
- `documents`: added `current_version` (Integer, default 1).
- `processing_jobs`: added `progress_percent` (Integer, default 0), `max_retries` (Integer, default 3), `idempotency_key` (String(128), indexed), `cancelled_at` (DateTime).
- `extracted_contents`: added `block_type` (String(32), default `"text"`), `metadata_json` (JSON).

Verified `upgrade head`, `downgrade 006_phase3_identity_security`, and re-`upgrade head` on SQLite.
