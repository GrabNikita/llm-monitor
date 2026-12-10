"""Выбор доступного провайдера ресурсов GPU."""

import logging

from llmmon.resources.providers.gpu.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.gpu.nvidia_smi_resource_provider import (
    NvidiaSMIResourceProvider,
)
from llmmon.resources.providers.gpu.pynvml_resource_provider import (
    PynvmlResourceProvider,
)

logger = logging.getLogger(__name__)


def select_gpu_provider() -> BaseResourceProvider | None:
    """Возвращает первый доступный провайдер GPU: NVML → nvidia-smi → None."""
    provider = PynvmlResourceProvider()
    if provider.is_available():
        return provider

    provider = NvidiaSMIResourceProvider()
    if provider.is_available():
        return provider

    logger.warning("No GPU resource provider is available")
    return None
