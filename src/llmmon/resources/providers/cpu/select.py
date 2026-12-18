"""Выбор доступного провайдера ресурсов CPU."""

import logging

from llmmon.resources.providers.cpu.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.cpu.procfs_resource_provider import (
    ProcfsResourceProvider,
)
from llmmon.resources.providers.cpu.psutil_resource_provider import (
    PsutilResourceProvider,
)

logger = logging.getLogger(__name__)


def select_cpu_provider() -> BaseResourceProvider | None:
    """Возвращает первый доступный провайдер CPU: psutil → /proc/stat → None."""
    for provider_cls in (PsutilResourceProvider, ProcfsResourceProvider):
        provider = provider_cls()
        if provider.is_available():
            return provider

    logger.warning("No CPU resource provider is available")
    return None
