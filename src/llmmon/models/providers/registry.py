"""Набор провайдеров моделей: агрегирует модели и маршрутизирует действия."""

import logging
from collections.abc import Iterable

from llmmon.models.providers.base import BaseModelProvider, Model
from llmmon.models.providers.llama_cpp import LlamaCppProvider
from llmmon.models.providers.ollama import OllamaProvider

logger = logging.getLogger(__name__)


class ModelProviderRegistry:
    """Все источники моделей (Ollama, llama.cpp) с единым списком и старт/стопом."""

    def __init__(self, providers: Iterable[BaseModelProvider] | None = None):
        if providers is None:
            providers = [OllamaProvider(), LlamaCppProvider()]
        self.providers = list(providers)

    def list_installed(self) -> list[Model]:
        return self._collect("list_installed")

    def list_running(self) -> list[Model]:
        return self._collect("list_running")

    def provider_for(self, source: str) -> BaseModelProvider | None:
        for provider in self.providers:
            if provider.get_name() == source:
                return provider
        return None

    def start(self, source: str, name: str) -> bool:
        provider = self._provider_for(source, "start")
        return provider.start(name) if provider is not None else False

    def stop(self, source: str, name: str) -> bool:
        provider = self._provider_for(source, "stop")
        return provider.stop(name) if provider is not None else False

    def _provider_for(self, source: str, action: str) -> BaseModelProvider | None:
        provider = self.provider_for(source)
        if provider is None:
            logger.warning("Unknown model provider for %s: %s", action, source)
        return provider

    def _collect(self, method: str) -> list[Model]:
        models = []
        for provider in self.providers:
            try:
                models.extend(getattr(provider, method)())
            except Exception:
                logger.exception(
                    "Unexpected error reading models from %s", provider.get_name()
                )
        return models
