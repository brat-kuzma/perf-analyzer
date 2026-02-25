from unittest.mock import AsyncMock, patch

import pytest

from src.graph.nodes.image_analyzer import image_analyzer
from src.graph.state import AgentState, Severity
from src.llm.base import LLMResponse, LLMUsage


@pytest.mark.asyncio
async def test_skips_when_no_screenshots():
    state: AgentState = {"grafana_screenshots": [], "image_findings": [], "llm_usage": []}
    result = await image_analyzer(state)
    assert result == {}


@pytest.mark.asyncio
@patch("src.graph.nodes.image_analyzer.LLMFactory")
async def test_parses_valid_json_response(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate_vision = AsyncMock(return_value=LLMResponse(
        content='[{"title":"CPU spike","detail":"CPU hit 95%","severity":"high","evidence":"panel 3"}]',
        usage=LLMUsage(prompt_tokens=200, completion_tokens=50, total_tokens=250, model="test", provider="test"),
    ))
    mock_factory_cls.return_value.get_vision_client.return_value = mock_client

    state: AgentState = {
        "grafana_screenshots": ["base64data"],
        "image_findings": [],
        "llm_usage": [],
    }
    result = await image_analyzer(state)

    assert len(result["image_findings"]) == 1
    assert result["image_findings"][0].title == "CPU spike"
    assert result["image_findings"][0].severity == Severity.HIGH
    assert len(result["llm_usage"]) == 1
    assert result["llm_usage"][0]["node"] == "image_analyzer"


@pytest.mark.asyncio
@patch("src.graph.nodes.image_analyzer.LLMFactory")
async def test_handles_markdown_fenced_json(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate_vision = AsyncMock(return_value=LLMResponse(
        content='```json\n[{"title":"Latency","detail":"p99 > 2s","severity":"medium","evidence":"graph"}]\n```',
        usage=LLMUsage(prompt_tokens=100, completion_tokens=30, total_tokens=130, model="test", provider="test"),
    ))
    mock_factory_cls.return_value.get_vision_client.return_value = mock_client

    state: AgentState = {
        "grafana_screenshots": ["img1"],
        "image_findings": [],
        "llm_usage": [],
    }
    result = await image_analyzer(state)
    assert len(result["image_findings"]) == 1
    assert result["image_findings"][0].title == "Latency"


@pytest.mark.asyncio
@patch("src.graph.nodes.image_analyzer.LLMFactory")
async def test_handles_non_json_response(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate_vision = AsyncMock(return_value=LLMResponse(
        content="The dashboard shows high CPU usage across all pods.",
        usage=LLMUsage(prompt_tokens=100, completion_tokens=20, total_tokens=120, model="test", provider="test"),
    ))
    mock_factory_cls.return_value.get_vision_client.return_value = mock_client

    state: AgentState = {
        "grafana_screenshots": ["img1"],
        "image_findings": [],
        "llm_usage": [],
    }
    result = await image_analyzer(state)
    assert len(result["image_findings"]) == 1
    assert result["image_findings"][0].title == "Grafana analysis (raw)"
    assert result["image_findings"][0].severity == Severity.MEDIUM


@pytest.mark.asyncio
@patch("src.graph.nodes.image_analyzer.LLMFactory")
async def test_limits_to_max_screenshots(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate_vision = AsyncMock(return_value=LLMResponse(
        content="[]",
        usage=LLMUsage(prompt_tokens=50, completion_tokens=5, total_tokens=55, model="test", provider="test"),
    ))
    mock_factory_cls.return_value.get_vision_client.return_value = mock_client

    state: AgentState = {
        "grafana_screenshots": [f"img{i}" for i in range(10)],
        "image_findings": [],
        "llm_usage": [],
    }
    await image_analyzer(state)

    call_args = mock_client.generate_vision.call_args
    assert len(call_args.kwargs.get("images_b64", call_args[1].get("images_b64", []))) <= 4
