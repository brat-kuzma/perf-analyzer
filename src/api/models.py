"""Pydantic request / response models for the REST API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from src.graph.state import Anomaly, Finding, Recommendation, TokenUsageSummary

_MAX_LOG_ITEMS = 20
_MAX_LOG_TEXT_LEN = 500_000  # ~500 KB per log entry
_MAX_SCREENSHOTS = 4
_MAX_SCREENSHOT_B64_LEN = 10_000_000  # ~7.5 MB decoded
_MAX_HEAPDUMP_LEN = 1_000_000


class AnalysisInput(BaseModel):
    """Payload for POST /analyze."""

    gc_logs: list[str] = Field(
        default_factory=list, max_length=_MAX_LOG_ITEMS, description="Raw GC log texts (JDK 11+ unified format)",
    )
    app_logs: list[str] = Field(
        default_factory=list, max_length=_MAX_LOG_ITEMS, description="Application log texts",
    )
    k8s_logs: list[str] = Field(
        default_factory=list, max_length=_MAX_LOG_ITEMS, description="Kubernetes container / pod log texts",
    )
    thread_dumps: list[str] = Field(
        default_factory=list, max_length=_MAX_LOG_ITEMS, description="Java thread dump texts",
    )
    heapdump_summary: str = Field(
        default="", max_length=_MAX_HEAPDUMP_LEN, description="Optional heap dump summary text",
    )
    grafana_screenshots: list[str] = Field(
        default_factory=list,
        max_length=_MAX_SCREENSHOTS,
        description="Base64-encoded PNG screenshots from Grafana dashboards (max 4)",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional metadata: service_name, version, test parameters, etc.",
    )

    @field_validator("gc_logs", "app_logs", "k8s_logs", "thread_dumps", mode="after")
    @classmethod
    def validate_log_entry_length(cls, v: list[str]) -> list[str]:
        for i, entry in enumerate(v):
            if len(entry) > _MAX_LOG_TEXT_LEN:
                raise ValueError(f"Log entry {i} exceeds max length of {_MAX_LOG_TEXT_LEN} characters")
        return v

    @field_validator("grafana_screenshots", mode="after")
    @classmethod
    def validate_screenshot_size(cls, v: list[str]) -> list[str]:
        for i, img in enumerate(v):
            if len(img) > _MAX_SCREENSHOT_B64_LEN:
                raise ValueError(f"Screenshot {i} exceeds max base64 length of {_MAX_SCREENSHOT_B64_LEN} characters")
        return v

    model_config = {"json_schema_extra": {
        "examples": [{
            "gc_logs": ["[1.234s] GC(0) Pause Young 100M->50M(512M) 15.3ms"],
            "k8s_logs": ["ERROR OOMKilled container myapp"],
            "metadata": {"service_name": "payment-service", "test_profile": "peak_load_500rps"},
        }]
    }}


class AnalysisResponse(BaseModel):
    """Response from POST /analyze."""

    markdown_report: str = Field(description="Full analysis report in Markdown format")
    findings: list[Finding] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    token_usage: TokenUsageSummary = Field(default_factory=TokenUsageSummary)
    meta: dict[str, Any] = Field(default_factory=dict, description="Execution metadata")


class HealthResponse(BaseModel):
    status: str = "ok"


class VersionResponse(BaseModel):
    version: str
    name: str
