"""FastAPI application — entry point."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.models import AnalysisInput, AnalysisResponse, HealthResponse, VersionResponse
from src.api.rate_limit import RateLimitMiddleware
from src.config import settings
from src.graph.graph import run_analysis
from src.graph.state import AgentState

APP_VERSION = "0.1.0"

logging.basicConfig(
    level=getattr(logging, settings.app_log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("perf-analyzer %s starting", APP_VERSION)
    yield
    logger.info("perf-analyzer shutting down")


app = FastAPI(
    title="Performance Analyzer",
    description="LangGraph agent that analyses load-test artifacts and produces actionable reports.",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, max_requests=10, window_seconds=60)


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health():
    return HealthResponse()


@app.get("/version", response_model=VersionResponse, tags=["system"])
async def version():
    return VersionResponse(version=APP_VERSION, name="perf-analyzer")


@app.post("/analyze", response_model=AnalysisResponse, tags=["analysis"])
async def analyze(payload: AnalysisInput):
    start = time.perf_counter()

    initial_state: AgentState = {
        "gc_logs": payload.gc_logs,
        "app_logs": payload.app_logs,
        "k8s_logs": payload.k8s_logs,
        "thread_dumps": payload.thread_dumps,
        "heapdump_summary": payload.heapdump_summary,
        "grafana_screenshots": payload.grafana_screenshots,
        "metadata": payload.metadata,
    }

    report = await run_analysis(initial_state)
    elapsed = round(time.perf_counter() - start, 2)

    return AnalysisResponse(
        markdown_report=report.markdown,
        findings=report.findings,
        anomalies=report.anomalies,
        recommendations=report.recommendations,
        token_usage=report.token_usage,
        meta={
            "elapsed_seconds": elapsed,
            "llm_provider": settings.llm_provider,
        },
    )
