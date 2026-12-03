# Phase 4 — Frontend Guide

Existing `DocumentsView` continues to work with `POST /documents` (default `async_mode=false` for backwards compatibility) and can pass `async_mode=true` to poll `GET /documents/{id}/status` for `progress_percent` and job state, or call `GET /documents/search` for cited chunk retrieval.
