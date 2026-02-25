"""Builds a Markdown report from structured analysis data."""
from __future__ import annotations

from typing import Any

from src.graph.state import Anomaly, Finding, Recommendation


def build_markdown(
    findings: list[Finding],
    anomalies: list[Anomaly],
    recommendations: list[Recommendation],
    metadata: dict[str, Any],
) -> str:
    parts: list[str] = []

    service = metadata.get("service_name", "Unknown Service")
    parts.append(f"# Performance Analysis Report — {service}\n")

    if metadata:
        parts.append("## Test Metadata\n")
        for k, v in metadata.items():
            parts.append(f"- **{k}**: {v}")
        parts.append("")

    parts.append("## Detected Anomalies\n")
    if anomalies:
        for a in anomalies:
            parts.append(f"### [{a.severity.value.upper()}] {a.title}\n")
            parts.append(f"{a.description}\n")
            if a.findings:
                parts.append("**Evidence:**\n")
                for f in a.findings[:5]:
                    parts.append(f"- {f.source}: {f.detail}")
                    if f.evidence:
                        parts.append(f"  - `{f.evidence}`")
            parts.append("")
    else:
        parts.append("No anomalies detected.\n")

    parts.append("## Recommendations\n")
    if recommendations:
        for i, r in enumerate(recommendations, 1):
            parts.append(f"{i}. **[{r.priority.value.upper()}] {r.title}**")
            parts.append(f"   {r.description}")
            if r.related_anomalies:
                parts.append(f"   _Related: {', '.join(r.related_anomalies)}_")
            parts.append("")
    else:
        parts.append("No specific recommendations.\n")

    parts.append("## Findings Summary\n")
    parts.append(f"Total findings: {len(findings)}\n")
    by_source: dict[str, int] = {}
    for f in findings:
        by_source[f.source] = by_source.get(f.source, 0) + 1
    for src, cnt in sorted(by_source.items()):
        parts.append(f"- {src}: {cnt}")

    return "\n".join(parts)
