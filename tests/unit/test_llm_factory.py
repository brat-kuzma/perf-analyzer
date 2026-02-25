import os

from src.llm.factory import LLMFactory
from src.llm.gigachat import GigaChatClient
from src.llm.openrouter import OpenRouterClient


def test_auto_text_returns_gigachat():
    factory = LLMFactory(provider="auto")
    client = factory.get_text_client()
    assert isinstance(client, GigaChatClient)


def test_auto_vision_returns_openrouter():
    factory = LLMFactory(provider="auto")
    client = factory.get_vision_client()
    assert isinstance(client, OpenRouterClient)


def test_explicit_openrouter_text():
    factory = LLMFactory(provider="openrouter")
    client = factory.get_text_client()
    assert isinstance(client, OpenRouterClient)


def test_explicit_gigachat_vision_fallback():
    factory = LLMFactory(provider="gigachat")
    client = factory.get_vision_client()
    assert isinstance(client, GigaChatClient)
