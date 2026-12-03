"""Central AI Gateway with circuit breaking, telemetry, and structured-output validation."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar

from pydantic import BaseModel

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.domain.intelligence.models import StructuredTenderIntelligence
from backend.app.infrastructure.ai.base import BaseAIProvider
from backend.app.infrastructure.ai.factory import get_ai_provider

logger = get_logger("tenderforge.ai_gateway")
TModel = TypeVar("TModel", bound=BaseModel)


@dataclass
class ProviderHealthState:
    consecutive_failures: int = 0
    circuit_open_until: float = 0.0
    total_calls: int = 0
    total_failures: int = 0
    total_tokens: int = 0
    total_latency_ms: float = 0.0
    last_model_used: Optional[str] = None
    last_error: Optional[str] = None


class AIGateway:
    """Provider-independent AI Gateway enforcing reliability, telemetry, and validation."""

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._health: Dict[str, ProviderHealthState] = {}
        self._executions: List[Dict[str, Any]] = []

    def _get_state(self, provider_id: str) -> ProviderHealthState:
        if provider_id not in self._health:
            self._health[provider_id] = ProviderHealthState()
        return self._health[provider_id]

    def is_circuit_open(self, provider_id: str) -> bool:
        state = self._get_state(provider_id)
        if state.circuit_open_until > time.monotonic():
            return True
        if state.circuit_open_until > 0:
            state.circuit_open_until = 0.0
            state.consecutive_failures = 0
        return False

    def select_route(self, task_type: str) -> Dict[str, Any]:
        """Return configured routing metadata (distinct from actual model used)."""
        return {
            "task_type": task_type,
            "configured_provider": settings.AI_PROVIDER,
            "configured_model": settings.AI_MODEL_NAME,
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_TOKENS,
        }

    async def extract_tender_intelligence(
        self,
        document_text: str,
        prompt_template: str,
        parameters: Optional[Dict[str, Any]] = None,
        provider_override: Optional[BaseAIProvider] = None,
    ) -> Tuple[StructuredTenderIntelligence, Dict[str, Any]]:
        provider = provider_override or get_ai_provider()
        provider_id = getattr(provider, "provider_id", settings.AI_PROVIDER or "unknown")
        state = self._get_state(provider_id)

        if self.is_circuit_open(provider_id):
            raise RuntimeError(
                f"AI Gateway circuit breaker OPEN for provider '{provider_id}'."
            )

        t0 = time.monotonic()
        state.total_calls += 1
        try:
            structured, meta = await provider.extract_intelligence(
                document_text=document_text,
                prompt_template=prompt_template,
                parameters=parameters or {},
            )
            elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
            tokens = int(meta.get("total_tokens", 0) or 0)
            model_used = meta.get("model_id") or getattr(provider, "model_id", settings.AI_MODEL_NAME)

            state.consecutive_failures = 0
            state.total_tokens += tokens
            state.total_latency_ms += elapsed_ms
            state.last_model_used = model_used
            state.last_error = None

            telemetry = {
                "provider_id": provider_id,
                "model_used": model_used,
                "latency_ms": elapsed_ms,
                "tokens": tokens,
                "status": "success",
            }
            self._executions.append(telemetry)
            return structured, {**meta, **telemetry}
        except Exception as exc:
            elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
            state.total_failures += 1
            state.consecutive_failures += 1
            state.last_error = str(exc)
            if state.consecutive_failures >= self.failure_threshold:
                state.circuit_open_until = time.monotonic() + self.cooldown_seconds
            self._executions.append(
                {
                    "provider_id": provider_id,
                    "model_used": None,
                    "latency_ms": elapsed_ms,
                    "tokens": 0,
                    "status": "failed",
                    "error": str(exc),
                }
            )
            raise

    @staticmethod
    def parse_structured_json(
        raw_text: str,
        model_cls: Type[TModel],
        max_repair_attempts: int = 2,
    ) -> TModel:
        """Validate structured JSON against Pydantic with bounded fence/trailing-comma repair."""
        candidate = (raw_text or "").strip()
        for attempt in range(max_repair_attempts + 1):
            try:
                data = json.loads(candidate)
                return model_cls.model_validate(data)
            except Exception as exc:
                if attempt >= max_repair_attempts:
                    raise ValueError(
                        f"Malformed structured AI response after {max_repair_attempts} repair attempts: {exc}"
                    ) from exc
                # Strip markdown code fences or extract JSON object
                fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", candidate)
                if fenced:
                    candidate = fenced.group(1).strip()
                else:
                    candidate = re.sub(r",\s*([}\]])", r"\1", candidate)

        raise ValueError("Unreachable")

    def get_telemetry(self) -> Dict[str, Any]:
        return {
            "providers": {
                pid: {
                    "circuit_open": self.is_circuit_open(pid),
                    "total_calls": s.total_calls,
                    "total_failures": s.total_failures,
                    "total_tokens": s.total_tokens,
                    "avg_latency_ms": round(s.total_latency_ms / max(1, s.total_calls - s.total_failures), 2),
                    "last_model_used": s.last_model_used,
                    "last_error": s.last_error,
                }
                for pid, s in self._health.items()
            },
            "recent_executions": self._executions[-20:],
        }


ai_gateway = AIGateway()
