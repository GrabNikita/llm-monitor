"""Выбор доступного провайдера ресурсов ОЗУ."""

import logging

from llmmon.resources.providers.ram.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.ram.hwmon_resource_provider import (
    HwmonResourceProvider,
)
from llmmon.resources.providers.ram.procfs_resource_provider import (
    ProcfsResourceProvider,
)
from llmmon.resources.providers.ram.psutil_resource_provider import (
    PsutilResourceProvider,
)

logger = logging.getLogger(__name__)


def select_ram_provider() -> BaseResourceProvider | None:
    """Возвращает первый доступный провайдер ОЗУ: psutil → /proc/meminfo → hwmon → None.

    Провайдер выбирается один на все функции. Провайдер, не поддерживающий
    отдельную метрику (например, температура есть только у hwmon), возвращает
    по ней None — это не мешает выбору.
    """
    for provider_cls in (
        PsutilResourceProvider,
        ProcfsResourceProvider,
        HwmonResourceProvider,
    ):
        provider = provider_cls()
        if provider.is_available():
            return provider

    logger.warning("No RAM resource provider is available")
    return None
