from __future__ import annotations

import logging
import time
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from src.config import settings
from src.llm.base import ROLE_MAP, LLMClient, LLMResponse, LLMUsage, _TimerMixin

logger = logging.getLogger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterClient(LLMClient, _TimerMixin):
    provider_name = "openrouter"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        vision_model: str | None = None,
    ) -> None:
        self._api_key = api_key or settings.openrouter_api_key
        self._model_name = model or settings.openrouter_model
        self._vision_model_name = vision_model or settings.openrouter_vision_model

    def _make_llm(self, model: str, max_tokens: int, temperature: float) -> ChatOpenAI:
        return ChatOpenAI(
            model=model,
            openai_api_key=self._api_key,
            openai_api_base=OPENROUTER_BASE_URL,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=120,
        )

    async def generate(
        self,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        llm = self._make_llm(self._model_name, max_tokens, temperature)
        lc_messages = [
            ROLE_MAP.get(m["role"], HumanMessage)(content=m["content"])
            for m in messages
        ]
        start = time.perf_counter()
        result = await llm.ainvoke(lc_messages)
        elapsed = self._elapsed_ms(start)

        usage_meta = result.usage_metadata or {}
        usage = LLMUsage(
            prompt_tokens=usage_meta.get("input_tokens", 0),
            completion_tokens=usage_meta.get("output_tokens", 0),
            total_tokens=usage_meta.get("total_tokens", 0),
            model=self._model_name,
            provider=self.provider_name,
            latency_ms=elapsed,
        )
        logger.info("OpenRouter %s tokens=%d latency=%.0fms", self._model_name, usage.total_tokens, elapsed)
        return LLMResponse(content=result.content, usage=usage, raw=result)

    async def generate_vision(
        self,
        prompt: str,
        images_b64: list[str],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        llm = self._make_llm(self._vision_model_name, max_tokens, temperature)

        content_parts: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for img in images_b64:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{img}"},
            })
        message = HumanMessage(content=content_parts)

        start = time.perf_counter()
        result = await llm.ainvoke([message])
        elapsed = self._elapsed_ms(start)

        usage_meta = result.usage_metadata or {}
        usage = LLMUsage(
            prompt_tokens=usage_meta.get("input_tokens", 0),
            completion_tokens=usage_meta.get("output_tokens", 0),
            total_tokens=usage_meta.get("total_tokens", 0),
            model=self._vision_model_name,
            provider=self.provider_name,
            latency_ms=elapsed,
        )
        logger.info(
            "OpenRouter vision %s tokens=%d latency=%.0fms", self._vision_model_name, usage.total_tokens, elapsed,
        )
        return LLMResponse(content=result.content, usage=usage, raw=result)
