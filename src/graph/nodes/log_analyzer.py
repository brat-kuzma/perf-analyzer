"""Runs deterministic parsers on all log / dump artifacts and produces Findings."""
from __future__ import annotations

from src.graph.state import AgentState, Finding, Severity
from src.parsers.app_log_parser import parse_app_log
from src.parsers.gc_log_parser import parse_gc_log
from src.parsers.k8s_log_parser import parse_k8s_log
from src.parsers.thread_dump_parser import parse_thread_dump


def _severity_from_text(text: str) -> Severity:
    t = text.lower()
    if any(w in t for w in ("deadlock", "oom", "critical", "crash")):
        return Severity.CRITICAL
    if any(w in t for w in ("high", "leak", "growth")):
        return Severity.HIGH
    return Severity.MEDIUM


def log_analyzer(state: AgentState) -> dict:
    findings: list[Finding] = list(state.get("findings", []))

    for idx, gc_text in enumerate(state.get("gc_logs", [])):
        result = parse_gc_log(gc_text)
        for anomaly_text in result.anomalies:
            findings.append(Finding(
                source=f"gc_log_{idx}",
                title=anomaly_text.split(":")[0],
                detail=anomaly_text,
                severity=_severity_from_text(anomaly_text),
                evidence=f"events={len(result.events)} full_gc={result.full_gc_count} "
                         f"max_pause={result.max_pause_ms}ms heap_growth={result.heap_growth_mb}MB",
            ))

    for idx, td_text in enumerate(state.get("thread_dumps", [])):
        result = parse_thread_dump(td_text)
        for anomaly_text in result.anomalies:
            findings.append(Finding(
                source=f"thread_dump_{idx}",
                title=anomaly_text.split(":")[0],
                detail=anomaly_text,
                severity=_severity_from_text(anomaly_text),
                evidence=f"total={result.total_threads} blocked={result.blocked} "
                         f"deadlock={result.deadlock_detected}",
            ))

    for idx, k8s_text in enumerate(state.get("k8s_logs", [])):
        result = parse_k8s_log(k8s_text)
        for anomaly_text in result.anomalies:
            findings.append(Finding(
                source=f"k8s_log_{idx}",
                title=anomaly_text.split(":")[0],
                detail=anomaly_text,
                severity=_severity_from_text(anomaly_text),
                evidence=f"lines={result.total_lines} errors={result.error_count} "
                         f"oom={result.oom_events} restarts={result.restart_events}",
            ))

    for idx, app_text in enumerate(state.get("app_logs", [])):
        result = parse_app_log(app_text)
        for anomaly_text in result.anomalies:
            findings.append(Finding(
                source=f"app_log_{idx}",
                title=anomaly_text.split(":")[0],
                detail=anomaly_text,
                severity=_severity_from_text(anomaly_text),
                evidence=f"lines={result.total_lines} errors={result.error_count} "
                         f"top_exc={list(result.exception_classes.keys())[:3]}",
            ))

    return {"findings": findings}
