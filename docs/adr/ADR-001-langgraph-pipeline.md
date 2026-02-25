# ADR-001: Use LangGraph StateGraph for the analysis pipeline

## Status

Accepted

## Context

The performance analyzer needs to orchestrate multiple analysis steps:
input validation, log parsing, image analysis (via vision LLM), anomaly
aggregation, and recommendation generation (via text LLM). We need a
framework that supports typed state passing, parallel execution, and
easy extensibility.

## Decision

Use LangGraph `StateGraph` with a `TypedDict`-based `AgentState` to model
the analysis pipeline. Nodes are plain Python functions (sync or async)
that receive state and return partial state updates.

## Consequences

- **Positive**: Type-safe state, built-in support for parallel fan-out/fan-in,
  easy to add new nodes or conditional branches.
- **Positive**: Native async support aligns with FastAPI and LLM API calls.
- **Negative**: LangGraph is a relatively new framework; API may change across versions.
- **Mitigation**: Pin `langgraph>=0.4` and wrap graph compilation behind `build_graph()`.
