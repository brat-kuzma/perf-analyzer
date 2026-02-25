from __future__ import annotations

from enum import Enum
from typing import Any, TypedDict

from pydantic import BaseModel, Field


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AnomalyType(str, Enum):
    MEMORY_LEAK = "memory_leak"
    GC_PRESSURE = "gc_pressure"
    THREAD_DEADLOCK = "thread_deadlock"
    HIGH_CPU = "high_cpu"
    POD_RESTART = "pod_restart"
    ERROR_SPIKE = "error_spike"
    LATENCY_DEGRADATION = "latency_degradation"
    OOM_KILL = "oom_kill"
    SERVICE_CRASH = "service_crash"
    DISK_PRESSURE = "disk_pressure"
    CONNECTION_POOL_EXHAUSTION = "connection_pool_exhaustion"
    OTHER = "other"


class Finding(BaseModel):
    source: str = Field(description="Artifact that produced this finding (e.g. gc_log, thread_dump, grafana)")
    title: str
    detail: str
    severity: Severity = Severity.MEDIUM
    evidence: str = ""


class Anomaly(BaseModel):
    anomaly_type: AnomalyType
    title: str
    description: str
    severity: Severity
    findings: list[Finding] = Field(default_factory=list)


class Recommendation(BaseModel):
    title: str
    description: str
    priority: Severity = Severity.MEDIUM
    related_anomalies: list[str] = Field(default_factory=list)


class TokenUsageSummary(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    calls: int = 0


class Report(BaseModel):
    markdown: str = ""
    findings: list[Finding] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    token_usage: TokenUsageSummary = Field(default_factory=TokenUsageSummary)


class AgentState(TypedDict, total=False):
    # raw inputs
    gc_logs: list[str]
    app_logs: list[str]
    k8s_logs: list[str]
    thread_dumps: list[str]
    heapdump_summary: str
    grafana_screenshots: list[str]  # base64
    metadata: dict[str, Any]

    # intermediate
    parsed_gc: list[dict[str, Any]]
    parsed_threads: list[dict[str, Any]]
    parsed_k8s: list[dict[str, Any]]
    parsed_app: list[dict[str, Any]]

    findings: list[Finding]
    anomalies: list[Anomaly]
    image_findings: list[Finding]

    # final
    recommendations: list[Recommendation]
    report: Report

    # usage tracking
    llm_usage: list[dict[str, Any]]
