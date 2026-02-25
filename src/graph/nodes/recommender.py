"""Uses the text LLM to produce recommendations and the final report."""
from __future__ import annotations

import json
import logging

from src.config import settings
from src.graph.state import (
    AgentState,
    Recommendation,
    Report,
    Severity,
    TokenUsageSummary,
)
from src.llm.factory import LLMFactory
from src.reporting.report_builder import build_markdown
from src.utils.llm_helpers import parse_llm_json, track_llm_usage

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are a senior performance engineer. "
    "Given a JSON summary of anomalies found during a load test, produce:\n"
    "1. A list of actionable recommendations (JSON array of objects with keys: "
    '"title", "description", "priority" one of low/medium/high/critical, "related_anomalies" list of anomaly types).\n'
    "2. Be concise. Max 8 recommendations. Output ONLY valid JSON array, no markdown."
)


def _build_summary_for_llm(state: AgentState) -> str:
    """Compact anomaly summary to minimise token usage."""
    anomalies = state.get("anomalies", [])
    items = []
    for a in anomalies:
        items.append({
            "type": a.anomaly_type.value,
            "severity": a.severity.value,
            "title": a.title,
            "description": a.description[:300],
        })
    meta = state.get("metadata", {})
    return json.dumps({"service": meta.get("service_name", "unknown"), "anomalies": items}, ensure_ascii=False)


async def recommender(state: AgentState) -> AgentState:
    anomalies = state.get("anomalies", [])

    if not anomalies:
        report = Report(
            markdown="# Performance Analysis Report\n\nNo anomalies detected.",
            findings=state.get("findings", []),
            anomalies=[],
            recommendations=[],
        )
        state["recommendations"] = []
        state["report"] = report
        return state

    summary = _build_summary_for_llm(state)

    factory = LLMFactory()
    client = factory.get_text_client()
    response = await client.generate(
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": summary},
        ],
        max_tokens=settings.llm_max_output_tokens,
        temperature=0.3,
    )

    track_llm_usage(state, "recommender", response)

    recommendations: list[Recommendation] = []
    items = parse_llm_json(response)
    if items:
        for item in items:
            recommendations.append(Recommendation(
                title=item.get("title", ""),
                description=item.get("description", ""),
                priority=Severity(item.get("priority", "medium")),
                related_anomalies=item.get("related_anomalies", []),
            ))
    elif response.content.strip():
        recommendations.append(Recommendation(
            title="Raw LLM recommendations",
            description=response.content[:3000],
        ))

    total_usage = TokenUsageSummary()
    for u in state.get("llm_usage", []):
        total_usage.prompt_tokens += u.get("prompt_tokens", 0)
        total_usage.completion_tokens += u.get("completion_tokens", 0)
        total_usage.total_tokens += u.get("total_tokens", 0)
        total_usage.calls += 1

    findings = state.get("findings", [])
    report = Report(
        markdown=build_markdown(findings, anomalies, recommendations, state.get("metadata", {})),
        findings=findings,
        anomalies=anomalies,
        recommendations=recommendations,
        token_usage=total_usage,
    )

    state["recommendations"] = recommendations
    state["report"] = report
    return state
