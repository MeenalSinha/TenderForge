"""Deterministic AI Evaluation Framework (Phase 7)."""

from __future__ import annotations

from typing import Any, Dict, List, Type

from pydantic import BaseModel

from backend.app.infrastructure.ai.gateway import AIGateway


class AIEvaluationService:
    """Evaluates structured AI outputs against versioned test cases without fabricating metrics."""

    def evaluate_structured_cases(
        self,
        cases: List[Dict[str, Any]],
        model_cls: Type[BaseModel],
    ) -> Dict[str, Any]:
        total = len(cases)
        valid_count = 0
        citation_count = 0
        results: List[Dict[str, Any]] = []

        for case in cases:
            case_id = case.get("id", "unknown")
            raw_output = case.get("raw_output", "")
            requires_citation = bool(case.get("requires_citation", False))
            try:
                parsed = AIGateway.parse_structured_json(raw_output, model_cls)
                valid_count += 1
                has_citation = "[ProofLink:" in raw_output or "source" in parsed.model_dump()
                if not requires_citation or has_citation:
                    citation_count += 1
                results.append({"id": case_id, "valid": True, "has_citation": has_citation})
            except Exception as exc:
                results.append({"id": case_id, "valid": False, "error": str(exc)})

        return {
            "total_cases": total,
            "valid_structured_count": valid_count,
            "structured_validity_rate": round(valid_count / total, 4) if total else 0.0,
            "citation_compliance_rate": round(citation_count / total, 4) if total else 0.0,
            "results": results,
        }
