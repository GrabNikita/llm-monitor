"""Выбор доступного провайдера ресурсов GPU с учётом настроек пользователя."""

import logging

from llmmon.resources.providers.gpu.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.gpu.nvidia_smi_resource_provider import (
    NvidiaSMIResourceProvider,
)
from llmmon.resources.providers.gpu.pynvml_resource_provider import (
    PynvmlResourceProvider,
)
from llmmon.settings import gpu_settings

logger = logging.getLogger(__name__)


def available_gpu_providers() -> list[BaseResourceProvider]:
    """Все доступные провайдеры GPU в порядке приоритета (NVML → nvidia-smi)."""
    providers = (PynvmlResourceProvider(), NvidiaSMIResourceProvider())
    return [provider for provider in providers if provider.is_available()]


def select_gpu_provider() -> BaseResourceProvider | None:
    """Возвращает предпочтительный доступный провайдер GPU.

    Предпочтительный провайдер берётся из настроек; если он недоступен
    (или не задан), возвращается первый доступный: NVML → nvidia-smi → None.
    """
    providers = available_gpu_providers()
    if not providers:
        logger.warning("No GPU resource provider is available")
        return None

    preferred = gpu_settings.preferred_gpu_provider()
    if preferred:
        for provider in providers:
            if provider.get_name() == preferred:
                return provider
        logger.warning(
            "Preferred GPU provider %r is unavailable, falling back to auto",
            preferred,
        )
    return providers[0]
