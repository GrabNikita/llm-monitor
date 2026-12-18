"""Провайдер использования CPU через /proc/stat (procfs Linux)."""

import logging
from pathlib import Path

from llmmon.resources.providers.cpu.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

_STAT_PATH = Path("/proc/stat")

# /proc/stat: user nice system idle iowait irq softirq steal [guest guest_nice].
# guest/guest_nice уже входят в user/nice, поэтому в сумму не добавляются.
_CPU_FIELDS_COUNT = 8


class ProcfsResourceProvider(BaseResourceProvider):
    """Загрузка CPU из /proc/stat.

    Fallback на случай недоступности psutil. Загрузка считается по разнице
    двух снимков /proc/stat, поэтому первый вызов get_cpu_utilization()
    запоминает снимок и возвращает None. Температуру procfs не отдаёт —
    метод возвращает None.
    """

    def __init__(self, stat_path: Path = _STAT_PATH):
        self._stat_path = stat_path
        self._previous: tuple[int, int] | None = None

    def is_available(self) -> bool:
        return self._read_snapshot() is not None

    def get_name(self) -> str:
        return "/proc/stat"

    def get_cpu_utilization(self) -> int | None:
        snapshot = self._read_snapshot()
        if snapshot is None:
            return None

        previous = self._previous
        self._previous = snapshot
        if previous is None:
            return None

        busy_delta = snapshot[0] - previous[0]
        total_delta = snapshot[1] - previous[1]
        if total_delta <= 0:
            return None
        return round(busy_delta / total_delta * 100)

    def get_temperature(self) -> int | None:
        return None

    def _read_snapshot(self) -> tuple[int, int] | None:
        """Возвращает (busy, total) из первой строки cpu в /proc/stat."""
        try:
            text = self._stat_path.read_text()
        except OSError as exc:
            logger.warning("Error reading %s: %s", self._stat_path, exc)
            return None

        for line in text.splitlines():
            if not line.startswith("cpu "):
                continue
            fields = line.split()[1:]
            if len(fields) < _CPU_FIELDS_COUNT:
                return None
            try:
                values = [int(field) for field in fields]
            except ValueError:
                return None
            idle = values[3] + values[4]
            total = sum(values[:_CPU_FIELDS_COUNT])
            return total - idle, total
        return None
