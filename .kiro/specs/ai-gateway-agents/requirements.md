# Requirements — Phase 7: AI Gateway & Multi-Agent Intelligence 2.0

- **REQ-7.1**: Provide a central provider-independent AI Gateway with circuit breaking, token/cost/latency telemetry, and honest model-usage reporting.
- **REQ-7.2**: Support bounded structured-output JSON validation/repair without fabricating successful outputs from malformed responses.
- **REQ-7.3**: Manage external prompt templates with SHA-256 versioning (`PromptRegistry`).
- **REQ-7.4**: Enforce agent tool allowlists and human-only authority boundaries (`record_human_decision`, `approve_proposal`, `submit_bid`).
- **REQ-7.5**: Provide a deterministic AI evaluation suite (`AIEvaluationService`) measuring structured validity and citation presence.
