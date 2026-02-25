from __future__ import annotations

import logging

from src.config import settings
from src.llm.base import LLMClient
from src.llm.gigachat import GigaChatClient
from src.llm.openrouter import OpenRouterClient

logger = logging.getLogger(__name__)


class LLMFactory:
    """Builds LLMClient instances based on settings / explicit overrides.

    In ``auto`` mode the factory uses OpenRouter for vision tasks
    and GigaChat for text analysis (cheapest combination).
    """

    def __init__(self, provider: str | None = None) -> None:
        self._provider = (provider or settings.llm_provider).lower()

    def get_text_client(self) -> LLMClient:
        if self._provider in ("gigachat", "auto"):
            logger.info("LLMFactory: text -> GigaChat")
            return GigaChatClient()
        logger.info("LLMFactory: text -> OpenRouter")
        return OpenRouterClient()

    def get_vision_client(self) -> LLMClient:
        if self._provider in ("openrouter", "auto"):
            logger.info("LLMFactory: vision -> OpenRouter")
            return OpenRouterClient()
        logger.info("LLMFactory: vision -> GigaChat (fallback, no real vision)")
        return GigaChatClient()
