"""Validates and normalises raw inputs into AgentState."""
from __future__ import annotations

from src.graph.state import AgentState


def input_normalizer(state: AgentState) -> AgentState:
    state.setdefault("gc_logs", [])
    state.setdefault("app_logs", [])
    state.setdefault("k8s_logs", [])
    state.setdefault("thread_dumps", [])
    state.setdefault("heapdump_summary", "")
    state.setdefault("grafana_screenshots", [])
    state.setdefault("metadata", {})

    state.setdefault("findings", [])
    state.setdefault("anomalies", [])
    state.setdefault("image_findings", [])
    state.setdefault("recommendations", [])
    state.setdefault("llm_usage", [])

    return state
