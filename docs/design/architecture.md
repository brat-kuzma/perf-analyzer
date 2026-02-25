# Architecture Overview

## System purpose

perf-analyzer is a LangGraph-based agent that ingests load-test artifacts
(GC logs, thread dumps, K8s logs, application logs, Grafana screenshots)
and produces a structured performance analysis report with anomaly
detection, classification, and actionable recommendations.

## High-level data flow

```
Client (POST /analyze)
    |
    v
FastAPI endpoint
    |
    v
LangGraph StateGraph pipeline
    |
    +-- input_normalizer   (validates/defaults raw inputs)
    |
    +-- log_analyzer        \
    |                        |-- parallel fan-out
    +-- image_analyzer      /
    |
    +-- aggregator          (merges findings, classifies anomalies)
    |
    +-- recommender         (LLM-generated recommendations + report)
    |
    v
Report (Markdown + structured JSON)
```

## Layer architecture

### API layer (`src/api/`)

- FastAPI application with REST endpoints
- Pydantic models for request/response validation
- Input size constraints to prevent abuse

### Graph layer (`src/graph/`)

- LangGraph `StateGraph` with typed `AgentState` (TypedDict)
- 5 nodes forming a pipeline with parallel fan-out at the analysis stage
- Nodes are pure functions (sync or async) that return partial state updates

### Parser layer (`src/parsers/`)

- Deterministic regex-based parsers for each artifact type
- No LLM calls -- saves tokens and provides consistent baselines
- Each parser returns a typed dataclass result with extracted metrics and anomaly strings

### LLM layer (`src/llm/`)

- Abstract `LLMClient` base class (Strategy pattern)
- `GigaChatClient` and `OpenRouterClient` concrete implementations
- `LLMFactory` for provider routing (Factory pattern)
- Shared `ROLE_MAP` and `_TimerMixin` for cross-cutting concerns

### Reporting layer (`src/reporting/`)

- Markdown report builder that assembles findings, anomalies, and recommendations

### Configuration (`src/config.py`)

- Pydantic Settings loaded from `.env` file
- All secrets and tunables are externalized

## Key design decisions

1. **Deterministic parsers before LLM** -- reduces token usage and provides consistent baselines
2. **Parallel fan-out** -- `log_analyzer` and `image_analyzer` are independent and run concurrently
3. **Factory-based LLM routing** -- `auto` mode uses GigaChat for text (cost) and OpenRouter for vision (capability)
4. **Typed state** -- `AgentState` TypedDict ensures type safety across the pipeline
5. **Pydantic domain models** -- `Finding`, `Anomaly`, `Recommendation`, `Report` provide validation and serialization
