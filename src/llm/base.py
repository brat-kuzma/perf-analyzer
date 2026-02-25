from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage


@dataclass
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    model: str = ""
    provider: str = ""
    latency_ms: float = 0.0


@dataclass
class LLMResponse:
    content: str = ""
    usage: LLMUsage = field(default_factory=LLMUsage)
    raw: Any = None


class LLMClient(ABC):
    """Abstract LLM client that both GigaChat and OpenRouter adapters implement."""

    provider_name: str = "base"

    @abstractmethod
    async def generate(
        self,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        ...

    @abstractmethod
    async def generate_vision(
        self,
        prompt: str,
        images_b64: list[str],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        ...


ROLE_MAP: dict[str, type] = {
    "system": SystemMessage,
    "user": HumanMessage,
    "assistant": AIMessage,
}


class _TimerMixin:
    @staticmethod
    def _elapsed_ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 1)
