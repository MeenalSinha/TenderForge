"""Phase 7 AI Gateway, Prompt Versioning, Tool Security, and Evaluation Tests."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from backend.app.core.errors import SecurityError
from backend.app.domain.agents.registry import agent_registry
from backend.app.infrastructure.ai.base import BaseAIProvider
from backend.app.infrastructure.ai.gateway import AIGateway
from backend.app.infrastructure.ai.mock_adapter import MockAIProvider
from backend.app.infrastructure.ai.prompt_registry import PromptRegistry
from backend.app.integrations.switch.tools.handlers import tool_dispatcher
from backend.app.services.ai_evaluation_service import AIEvaluationService
from tests.helpers import run_sync


class _SampleSchema(BaseModel):
    title: str
    score: int


def test_ai_gateway_telemetry_and_circuit_breaker():
    gw = AIGateway(failure_threshold=2, cooldown_seconds=60.0)
    mock_provider = MockAIProvider()
    res, meta = run_sync(
        gw.extract_tender_intelligence(
            document_text="Mandatory ISO 9001.",
            prompt_template="Extract requirements",
            provider_override=mock_provider,
        )
    )
    assert res is not None
    assert meta["status"] == "success"
    telemetry = gw.get_telemetry()
    assert telemetry["providers"][mock_provider.provider_id]["total_calls"] == 1

    class _FailingProvider(BaseAIProvider):
        provider_id = "failing_test"
        model_id = "fail-1"

        async def extract_intelligence(self, document_text, prompt_template, parameters):
            raise RuntimeError("Upstream 503")

    failing = _FailingProvider()
    for _ in range(2):
        with pytest.raises(RuntimeError, match="Upstream 503"):
            run_sync(
                gw.extract_tender_intelligence(
                    document_text="test",
                    prompt_template="test",
                    provider_override=failing,
                )
            )

    assert gw.is_circuit_open("failing_test") is True
    with pytest.raises(RuntimeError, match="circuit breaker OPEN"):
        run_sync(
            gw.extract_tender_intelligence(
                document_text="test",
                prompt_template="test",
                provider_override=failing,
            )
        )


def test_structured_json_bounded_repair_and_rejection():
    fenced = '```json\n{"title": "Valid", "score": 95,}\n```'
    parsed = AIGateway.parse_structured_json(fenced, _SampleSchema)
    assert parsed.title == "Valid"
    assert parsed.score == 95

    with pytest.raises(ValueError, match="Malformed structured AI response"):
        AIGateway.parse_structured_json("{not valid json at all", _SampleSchema)


def test_prompt_registry_loads_versioned_templates():
    reg = PromptRegistry()
    prompts = reg.list_prompts()
    assert len(prompts) >= 1
    assert all(len(p.version_hash) == 12 for p in prompts)


def test_five_agents_preserved_and_human_tools_blocked(db_session):
    agents = agent_registry.list_agents()
    assert len(agents) == 5

    for human_tool in ("record_human_decision", "approve_proposal", "submit_bid"):
        with pytest.raises(SecurityError):
            tool_dispatcher.execute(
                db=db_session,
                tool_name=human_tool,
                arguments={},
                caller_id="proposal_architect",
                caller_type="agent",
            )


def test_ai_evaluation_service_deterministic():
    svc = AIEvaluationService()
    report = svc.evaluate_structured_cases(
        cases=[
            {"id": "c1", "raw_output": '{"title": "Alpha", "score": 90}'},
            {"id": "c2", "raw_output": "malformed"},
        ],
        model_cls=_SampleSchema,
    )
    assert report["total_cases"] == 2
    assert report["valid_structured_count"] == 1
    assert report["structured_validity_rate"] == 0.5
