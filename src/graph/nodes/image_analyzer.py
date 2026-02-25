"""Sends Grafana screenshots to a vision LLM and extracts findings."""
from __future__ import annotations

import logging

from src.config import settings
from src.graph.state import AgentState, Finding, Severity
from src.llm.factory import LLMFactory
from src.utils.llm_helpers import parse_llm_json, track_llm_usage

logger = logging.getLogger(__name__)

_VISION_PROMPT = (
    "You are a performance engineer. Analyse the Grafana dashboard screenshot(s). "
    "Return ONLY valid JSON — an array of objects with keys: "
    '"title", "detail", "severity" (low/medium/high/critical), "evidence". '
    "Focus on: anomalies, spikes, drops, saturation, error rates, latency degradation. "
    "Be concise, max 5 items."
)

_MAX_SCREENSHOTS = 4


async def image_analyzer(state: AgentState) -> dict:
    screenshots = state.get("grafana_screenshots", [])
    if not screenshots:
        return {}

    screenshots = screenshots[:_MAX_SCREENSHOTS]

    factory = LLMFactory()
    client = factory.get_vision_client()

    response = await client.generate_vision(
        prompt=_VISION_PROMPT,
        images_b64=screenshots,
        max_tokens=settings.llm_max_output_tokens,
        temperature=0.2,
    )

    track_llm_usage(state, "image_analyzer", response)

    image_findings: list[Finding] = list(state.get("image_findings", []))
    items = parse_llm_json(response)
    if items:
        for item in items:
            image_findings.append(Finding(
                source="grafana_screenshot",
                title=item.get("title", ""),
                detail=item.get("detail", ""),
                severity=Severity(item.get("severity", "medium")),
                evidence=item.get("evidence", ""),
            ))
    elif response.content.strip():
        image_findings.append(Finding(
            source="grafana_screenshot",
            title="Grafana analysis (raw)",
            detail=response.content[:2000],
            severity=Severity.MEDIUM,
        ))

    return {"image_findings": image_findings, "llm_usage": state.get("llm_usage", [])}
