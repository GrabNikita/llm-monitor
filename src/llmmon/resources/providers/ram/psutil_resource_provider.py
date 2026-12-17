"""Провайдер использования ОЗУ через psutil (psutil.virtual_memory)."""

import logging
from typing import Any

from llmmon.resources.providers.ram.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

_MIB = 1024 * 1024


class PsutilResourceProvider(BaseResourceProvider):
    """Общий и занятый объём ОЗУ и свопа через psutil.

    Температуру ОЗУ psutil не отдаёт — метод возвращает None
    (её читает HwmonResourceProvider).
    """

    def is_available(self) -> bool:
        return self._virtual_memory() is not None

    def get_name(self) -> str:
        return "psutil"

    def get_total_memory(self) -> int | None:
        memory = self._virtual_memory()
        if memory is None:
            return None
        return int(memory.total) // _MIB

    def get_used_memory(self) -> int | None:
        memory = self._virtual_memory()
        if memory is None:
            return None
        return int(memory.used) // _MIB

    def get_temperature(self) -> int | None:
        return None

    def get_total_swap(self) -> int | None:
        swap = self._swap_memory()
        if swap is None:
            return None
        return int(swap.total) // _MIB

    def get_used_swap(self) -> int | None:
        swap = self._swap_memory()
        if swap is None:
            return None
        return int(swap.used) // _MIB

    def _swap_memory(self) -> Any | None:
        try:
            import psutil
        except ImportError:
            return None
        try:
            return psutil.swap_memory()
        except OSError as exc:
            logger.warning("Error reading swap info via psutil: %s", exc)
            return None

    def _virtual_memory(self) -> Any | None:
        try:
            import psutil
        except ImportError:
            logger.warning("psutil is unavailable, RAM resources are not read")
            return None
        try:
            return psutil.virtual_memory()
        except OSError as exc:
            logger.warning("Error reading memory info via psutil: %s", exc)
            return None
