# perf-analyzer

LangGraph agent that analyses load-test artifacts (GC logs, thread dumps, Kubernetes logs, application logs, Grafana screenshots) and produces actionable performance reports with anomaly detection and recommendations.

## Architecture

```
POST /analyze  -->  FastAPI
                      |
                  StateGraph pipeline
                      |
        +-------------+-------------+
        |                           |
  input_normalizer            (validates raw inputs)
        |
  +-----+------+
  |            |
log_analyzer  image_analyzer    (parallel: deterministic parsers + vision LLM)
  |            |
  +-----+------+
        |
    aggregator                  (merges findings into typed anomalies)
        |
    recommender                 (text LLM generates actionable recommendations)
        |
      Report                    (Markdown + structured JSON)
```

### Key components

| Layer | Module | Purpose |
|-------|--------|---------|
| API | `src/api/` | FastAPI REST endpoints (`/health`, `/version`, `/analyze`) |
| Graph | `src/graph/` | LangGraph `StateGraph` definition and node functions |
| Parsers | `src/parsers/` | Deterministic regex-based parsers for GC, thread dump, K8s, and app logs |
| LLM | `src/llm/` | Abstract `LLMClient` with GigaChat and OpenRouter adapters, factory-based routing |
| Reporting | `src/reporting/` | Markdown report builder |
| Config | `src/config.py` | Pydantic Settings loaded from `.env` |

### Design patterns

- **Pipeline (Chain of Responsibility)** -- `StateGraph` nodes process state sequentially
- **Factory** -- `LLMFactory` selects GigaChat or OpenRouter based on configuration
- **Strategy / Adapter** -- `LLMClient` ABC with concrete `GigaChatClient` and `OpenRouterClient`
- **Typed State** -- `AgentState` (TypedDict) + Pydantic domain models

## Prerequisites

- Python 3.11+
- API credentials for at least one LLM provider (GigaChat or OpenRouter)

## Setup

```bash
# Clone and enter the project
cd langgraph_v3

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GIGACHAT_CREDENTIALS` | | GigaChat auth token |
| `GIGACHAT_MODEL` | `GigaChat-Pro` | GigaChat model name |
| `GIGACHAT_SCOPE` | `GIGACHAT_API_PERS` | GigaChat API scope |
| `OPENROUTER_API_KEY` | | OpenRouter API key |
| `OPENROUTER_MODEL` | `google/gemini-2.0-flash-001` | OpenRouter text model |
| `OPENROUTER_VISION_MODEL` | `google/gemini-2.0-flash-001` | OpenRouter vision model |
| `LLM_PROVIDER` | `auto` | Provider routing: `gigachat`, `openrouter`, or `auto` |
| `LLM_MAX_INPUT_TOKENS` | `8000` | Max input tokens per LLM call |
| `LLM_MAX_OUTPUT_TOKENS` | `4096` | Max output tokens per LLM call |
| `APP_LOG_LEVEL` | `INFO` | Logging level |
| `CORS_ALLOWED_ORIGINS` | `*` | Comma-separated list of allowed CORS origins |
| `GIGACHAT_VERIFY_SSL` | `true` | Enable/disable SSL verification for GigaChat |

## Running

```bash
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

The API documentation is available at `http://localhost:8000/docs` (Swagger UI).

## API usage

### Health check

```bash
curl http://localhost:8000/health
```

### Analyse load-test artifacts

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "gc_logs": ["[0.500s] GC(0) Pause Young (Normal) 120M->60M(512M) 12.5ms"],
    "k8s_logs": ["ERROR OOMKilled container myapp"],
    "metadata": {"service_name": "payment-service", "test_profile": "peak_load_500rps"}
  }'
```

The response contains:
- `markdown_report` -- full Markdown report
- `findings` -- individual findings from parsers and vision LLM
- `anomalies` -- grouped and classified anomalies
- `recommendations` -- LLM-generated actionable recommendations
- `token_usage` -- LLM token consumption summary

See `docs/rest/perf_analyzer.http` for more examples (VS Code REST Client).

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/
```

## Project structure

```
src/
├── api/
│   ├── main.py              # FastAPI app, endpoints
│   └── models.py            # Request/response Pydantic models
├── graph/
│   ├── graph.py             # StateGraph definition and compilation
│   ├── state.py             # AgentState, Finding, Anomaly, Report models
│   └── nodes/
│       ├── input_normalizer.py   # Validates and defaults raw inputs
│       ├── log_analyzer.py       # Runs deterministic parsers, produces Findings
│       ├── image_analyzer.py     # Vision LLM analysis of Grafana screenshots
│       ├── aggregator.py         # Merges findings into typed Anomalies
│       └── recommender.py        # Text LLM recommendations + final Report
├── llm/
│   ├── base.py              # LLMClient ABC, LLMResponse, LLMUsage
│   ├── factory.py           # LLMFactory (provider routing)
│   ├── gigachat.py          # GigaChat adapter
│   └── openrouter.py        # OpenRouter adapter
├── parsers/
│   ├── gc_log_parser.py     # JDK 11+ unified GC log parser
│   ├── thread_dump_parser.py # Java thread dump parser
│   ├── k8s_log_parser.py    # Kubernetes log parser
│   └── app_log_parser.py    # Generic application log parser
├── reporting/
│   └── report_builder.py    # Markdown report generator
└── config.py                # Pydantic Settings

tests/
├── unit/                    # Unit tests for parsers, aggregator, factory, report builder
└── integration/             # Integration tests for FastAPI endpoints
```

## License

Private / Internal use.
