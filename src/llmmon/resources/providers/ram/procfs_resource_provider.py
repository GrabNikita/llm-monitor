"""Провайдер использования ОЗУ через /proc/meminfo (procfs Linux)."""

import logging
from pathlib import Path

from llmmon.resources.providers.ram.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

_MEMINFO_PATH = Path("/proc/meminfo")

_KIB_PER_MIB = 1024


class ProcfsResourceProvider(BaseResourceProvider):
    """Общий и занятый объём ОЗУ из /proc/meminfo.

    Fallback на случай недоступности psutil: те же данные, что читает psutil.
    Занятая память считается как MemTotal - MemAvailable (MemAvailable есть
    в ядрах 3.14+). Температуру procfs не отдаёт — метод возвращает None.
    """

    def __init__(self, meminfo_path: Path = _MEMINFO_PATH):
        self._meminfo_path = meminfo_path

    def is_available(self) -> bool:
        return self._read_meminfo() is not None

    def get_name(self) -> str:
        return "/proc/meminfo"

    def get_total_memory(self) -> int | None:
        info = self._read_meminfo()
        if info is None or "MemTotal" not in info:
            return None
        return info["MemTotal"] // _KIB_PER_MIB

    def get_used_memory(self) -> int | None:
        info = self._read_meminfo()
        if info is None or "MemTotal" not in info or "MemAvailable" not in info:
            return None
        return (info["MemTotal"] - info["MemAvailable"]) // _KIB_PER_MIB

    def get_temperature(self) -> int | None:
        return None

    def get_total_swap(self) -> int | None:
        info = self._read_meminfo()
        if info is None or "SwapTotal" not in info:
            return None
        return info["SwapTotal"] // _KIB_PER_MIB

    def get_used_swap(self) -> int | None:
        info = self._read_meminfo()
        if info is None or "SwapTotal" not in info or "SwapFree" not in info:
            return None
        return (info["SwapTotal"] - info["SwapFree"]) // _KIB_PER_MIB

    def _read_meminfo(self) -> dict[str, int] | None:
        try:
            text = self._meminfo_path.read_text()
        except OSError as exc:
            logger.warning("Error reading %s: %s", self._meminfo_path, exc)
            return None

        info: dict[str, int] = {}
        for line in text.splitlines():
            key, separator, rest = line.partition(":")
            if not separator:
                continue
            value = rest.strip()
            # значения в /proc/meminfo выдаются в кибибайтах
            if not value.endswith("kB"):
                continue
            try:
                info[key.strip()] = int(value[:-2].strip())
            except ValueError:
                continue
        return info or None
