"""Integration tests for the FastAPI endpoints.

These tests use only deterministic parsing (no real LLM calls)
by sending payloads with no grafana_screenshots and mocking
the recommender LLM call.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.llm.base import LLMResponse, LLMUsage

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_version():
    r = client.get("/version")
    assert r.status_code == 200
    data = r.json()
    assert "version" in data
    assert "name" in data


_MOCK_RECOMMENDATIONS = '[{"title":"Increase heap","description":"Set Xmx to 2G","priority":"high","related_anomalies":["gc_pressure"]}]'


@patch("src.graph.nodes.recommender.LLMFactory")
def test_analyze_gc_only(mock_factory_cls):
    mock_client = AsyncMock()
    mock_client.generate = AsyncMock(return_value=LLMResponse(
        content=_MOCK_RECOMMENDATIONS,
        usage=LLMUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150, model="mock", provider="mock"),
    ))
    mock_factory = mock_factory_cls.return_value
    mock_factory.get_text_client.return_value = mock_client

    payload = {
        "gc_logs": [
            "[0.500s] GC(0) Pause Young (Normal) 120M->60M(512M) 12.5ms\n"
            "[5.000s] GC(1) Pause Full (Ergonomics) 400M->350M(512M) 1200.0ms\n"
            "[8.000s] GC(2) Pause Full (Ergonomics) 420M->380M(512M) 1500.0ms\n"
            "[11.00s] GC(3) Pause Full (Ergonomics) 440M->400M(512M) 1800.0ms\n"
            "[14.00s] GC(4) Pause Full (Ergonomics) 450M->420M(512M) 2100.0ms\n"
            "[17.00s] GC(5) Pause Full (Ergonomics) 460M->440M(512M) 2500.0ms\n"
            "[20.00s] GC(6) Pause Full (Ergonomics) 470M->460M(512M) 2800.0ms"
        ],
        "metadata": {"service_name": "test-svc"},
    }

    r = client.post("/analyze", json=payload)
    assert r.status_code == 200
    data = r.json()

    assert len(data["findings"]) > 0
    assert len(data["anomalies"]) > 0
    assert len(data["recommendations"]) > 0
    assert "markdown_report" in data
    assert data["token_usage"]["total_tokens"] > 0


@patch("src.graph.nodes.recommender.LLMFactory")
def test_analyze_empty_input(mock_factory_cls):
    r = client.post("/analyze", json={})
    assert r.status_code == 200
    data = r.json()
    assert data["findings"] == []
    assert "No anomalies" in data["markdown_report"]
