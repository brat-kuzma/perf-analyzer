from unittest.mock import AsyncMock, patch

import pytest

from src.graph.nodes.recommender import recommender
from src.graph.state import AgentState, Anomaly, AnomalyType, Finding, Severity
from src.llm.base import LLMResponse, LLMUsage


def _sample_state_with_anomalies() -> AgentState:
    finding = Finding(source="gc_log_0", title="Full GC", detail="High Full GC", severity=Severity.HIGH)
    anomaly = Anomaly(
        anomaly_type=AnomalyType.GC_PRESSURE,
        title="GC Pressure (1 finding(s))",
        description="High Full GC",
        severity=Severity.HIGH,
        findings=[finding],
    )
    return {
        "findings": [finding],
        "anomalies": [anomaly],
        "metadata": {"service_name": "test-svc"},
        "llm_usage": [],
    }


@pytest.mark.asyncio
async def test_no_anomalies_produces_empty_report():
    state: AgentState = {
        "findings": [],
        "anomalies": [],
        "metadata": {},
        "llm_usage": [],
    }
    result = await recommender(state)

    assert "No anomalies" in result["report"].markdown
    assert result["recommendations"] == []


@pytest.mark.asyncio
@patch("src.graph.nodes.recommender.LLMFactory")
async def test_parses_valid_recommendations(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate = AsyncMock(return_value=LLMResponse(
        content=(
            '[{"title":"Increase heap","description":"Set Xmx to 2G",'
            '"priority":"high","related_anomalies":["gc_pressure"]}]'
        ),
        usage=LLMUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150, model="mock", provider="mock"),
    ))
    mock_factory_cls.return_value.get_text_client.return_value = mock_client

    state = _sample_state_with_anomalies()
    result = await recommender(state)

    assert len(result["recommendations"]) == 1
    assert result["recommendations"][0].title == "Increase heap"
    assert result["recommendations"][0].priority == Severity.HIGH
    assert "gc_pressure" in result["recommendations"][0].related_anomalies

    assert result["report"].markdown != ""
    assert result["report"].token_usage.total_tokens > 0
    assert result["report"].token_usage.calls == 1


@pytest.mark.asyncio
@patch("src.graph.nodes.recommender.LLMFactory")
async def test_handles_non_json_recommendations(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate = AsyncMock(return_value=LLMResponse(
        content="You should increase heap size and add connection pooling.",
        usage=LLMUsage(prompt_tokens=100, completion_tokens=30, total_tokens=130, model="mock", provider="mock"),
    ))
    mock_factory_cls.return_value.get_text_client.return_value = mock_client

    state = _sample_state_with_anomalies()
    result = await recommender(state)

    assert len(result["recommendations"]) == 1
    assert result["recommendations"][0].title == "Raw LLM recommendations"


@pytest.mark.asyncio
@patch("src.graph.nodes.recommender.LLMFactory")
async def test_tracks_llm_usage(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate = AsyncMock(return_value=LLMResponse(
        content='[{"title":"Fix","description":"Do it","priority":"medium","related_anomalies":[]}]',
        usage=LLMUsage(prompt_tokens=80, completion_tokens=40, total_tokens=120, model="m", provider="p"),
    ))
    mock_factory_cls.return_value.get_text_client.return_value = mock_client

    state = _sample_state_with_anomalies()
    result = await recommender(state)

    usage_entries = result["llm_usage"]
    assert any(u["node"] == "recommender" for u in usage_entries)


@pytest.mark.asyncio
@patch("src.graph.nodes.recommender.LLMFactory")
async def test_markdown_report_contains_service_name(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate = AsyncMock(return_value=LLMResponse(
        content=(
            '[{"title":"Tune GC","description":"Switch to G1",'
            '"priority":"medium","related_anomalies":["gc_pressure"]}]'
        ),
        usage=LLMUsage(prompt_tokens=50, completion_tokens=30, total_tokens=80, model="m", provider="p"),
    ))
    mock_factory_cls.return_value.get_text_client.return_value = mock_client

    state = _sample_state_with_anomalies()
    result = await recommender(state)

    assert "test-svc" in result["report"].markdown
