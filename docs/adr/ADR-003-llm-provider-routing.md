# ADR-003: Factory-based LLM provider routing

## Status

Accepted

## Context

The system needs two types of LLM capabilities: text analysis (for
recommendation generation) and vision analysis (for Grafana screenshot
interpretation). Different providers excel at different tasks and have
different cost profiles. GigaChat is cost-effective for Russian-language
text but lacks vision support. OpenRouter provides access to vision-capable
models like Gemini.

## Decision

Implement an `LLMClient` abstract base class with `generate()` and
`generate_vision()` methods (Strategy pattern). Concrete implementations
are `GigaChatClient` and `OpenRouterClient`. An `LLMFactory` (Factory
pattern) routes requests based on a configurable `LLM_PROVIDER` setting:

- `auto`: GigaChat for text, OpenRouter for vision (optimal cost/capability)
- `gigachat`: GigaChat for everything (vision calls fall back to text-only)
- `openrouter`: OpenRouter for everything

## Consequences

- **Positive**: Easy to add new providers by implementing `LLMClient`.
- **Positive**: `auto` mode optimizes cost without sacrificing capability.
- **Positive**: Configuration-driven; no code changes needed to switch providers.
- **Negative**: Factory is instantiated inside graph nodes, making DI harder.
- **Mitigation**: Nodes can be unit-tested by patching `LLMFactory`.
