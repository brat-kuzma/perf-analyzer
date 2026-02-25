from __future__ import annotations

import logging
import time
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_gigachat import GigaChat

from src.config import settings
from src.llm.base import ROLE_MAP, LLMClient, LLMResponse, LLMUsage, _TimerMixin

logger = logging.getLogger(__name__)


class GigaChatClient(LLMClient, _TimerMixin):
    provider_name = "gigachat"

    def __init__(
        self,
        credentials: str | None = None,
        model: str | None = None,
        scope: str | None = None,
        verify_ssl: bool | None = None,
    ) -> None:
        self._model_name = model or settings.gigachat_model
        self._llm = GigaChat(
            credentials=credentials or settings.gigachat_credentials,
            model=self._model_name,
            scope=scope or settings.gigachat_scope,
            verify_ssl_certs=verify_ssl if verify_ssl is not None else settings.gigachat_verify_ssl,
            timeout=120,
            profanity_check=False,
        )

    async def generate(
        self,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        lc_messages = [
            ROLE_MAP.get(m["role"], HumanMessage)(content=m["content"])
            for m in messages
        ]
        self._llm.max_tokens = max_tokens
        self._llm.temperature = temperature

        start = time.perf_counter()
        result = await self._llm.ainvoke(lc_messages)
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
        logger.info("GigaChat %s tokens=%d latency=%.0fms", self._model_name, usage.total_tokens, elapsed)
        return LLMResponse(content=result.content, usage=usage, raw=result)

    async def generate_vision(
        self,
        prompt: str,
        images_b64: list[str],
        *,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        combined = prompt
        if images_b64:
            combined += "\n\n[GigaChat does not support vision; image data omitted]"
        return await self.generate(
            [{"role": "user", "content": combined}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
