"""Shared helpers for LLM response parsing and usage tracking."""
from __future__ import annotations

import json
import logging
from typing import Any

from src.graph.state import AgentState
from src.llm.base import LLMResponse

logger = logging.getLogger(__name__)


def parse_llm_json(response: LLMResponse) -> list[dict[str, Any]]:
    """Parse a JSON array from an LLM response, stripping markdown fences if present.

    Returns an empty list on parse failure.
    """
    text = response.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        items = json.loads(text)
        if isinstance(items, list):
            return items
    except (json.JSONDecodeError, ValueError):
        logger.warning("LLM returned non-JSON response; raw text length=%d", len(text))
    return []


def track_llm_usage(state: AgentState, node_name: str, response: LLMResponse) -> None:
    """Append token-usage entry for a node to the state's llm_usage list (mutates state)."""
    usage_list: list[dict] = list(state.get("llm_usage", []))
    usage_list.append({
        "node": node_name,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
        "model": response.usage.model,
        "provider": response.usage.provider,
    })
    state["llm_usage"] = usage_list
