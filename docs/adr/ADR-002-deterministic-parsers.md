# ADR-002: Deterministic parsers before LLM analysis

## Status

Accepted

## Context

Raw artifacts (GC logs, thread dumps, K8s logs, application logs) contain
structured patterns that can be reliably extracted with regex. Sending
entire raw logs to an LLM is expensive and produces inconsistent results
for well-defined patterns like GC pause times or OOMKilled events.

## Decision

Implement deterministic regex-based parsers (`src/parsers/`) that run
before any LLM calls. These parsers extract structured metrics, detect
known anomaly patterns, and produce `Finding` objects. The LLM is only
used for vision analysis (Grafana screenshots) and recommendation
generation (summarizing anomalies into actionable advice).

## Consequences

- **Positive**: Significantly reduced token usage (only anomaly summaries go to LLM).
- **Positive**: Consistent, reproducible results for known patterns.
- **Positive**: Fast execution for the parsing stage (no network calls).
- **Negative**: New log formats require parser updates.
- **Mitigation**: Parsers are modular and independently testable.
