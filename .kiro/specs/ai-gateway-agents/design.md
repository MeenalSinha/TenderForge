# Design — Phase 7: AI Gateway & Multi-Agent Intelligence 2.0

1. **`AIGateway` (`backend/app/infrastructure/ai/gateway.py`)**:
   - Tracks per-provider circuit breaker state (`closed`, `open` after `failure_threshold` consecutive failures), total requests, failures, tokens, estimated cost, and average latency.
   - `parse_structured_json(raw_text, model_cls, max_repair_attempts=2)` validates against Pydantic and raises `ValueError` if invalid after bounded repair.
2. **`PromptRegistry` (`backend/app/infrastructure/ai/prompt_registry.py`)**:
   - Loads templates from `settings.PROMPTS_DIR`, computing SHA-256 version digest and metadata.
3. **`AIEvaluationService` (`backend/app/services/ai_evaluation_service.py`)**:
   - Evaluates extraction/proposal outputs against versioned test cases deterministically.
