"""Провайдер ресурсов CPU через psutil."""

import logging
from typing import Any

from llmmon.resources.providers.cpu.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

# Порядок предпочтения датчиков температуры CPU в psutil.sensors_temperatures()
_TEMPERATURE_CHIPS = (
    "coretemp",
    "k10temp",
    "zenpower",
    "cpu_thermal",
    "soc_thermal",
    "acpitz",
)

# Подписи записей, которые обычно относятся к пакету/кристаллу CPU, а не к ядру
_TEMPERATURE_LABEL_MARKERS = ("package", "tctl", "tdie", "cpu")


class PsutilResourceProvider(BaseResourceProvider):
    """Загрузка и температура CPU через psutil.

    Загрузку psutil.cpu_percent(interval=None) считает между двумя вызовами,
    поэтому первый вызов после старта возвращает 0.0 — это штатное поведение
    psutil. Температура читается из sensors_temperatures(); если датчика CPU
    нет, метод возвращает None.
    """

    def __init__(self):
        self._temperature_warned = False

    def is_available(self) -> bool:
        return self._cpu_percent() is not None

    def get_name(self) -> str:
        return "psutil"

    def get_cpu_utilization(self) -> int | None:
        utilization = self._cpu_percent()
        if utilization is None:
            return None
        return round(utilization)

    def get_temperature(self) -> int | None:
        temperature = self._read_temperature()
        if temperature is None and not self._temperature_warned:
            logger.warning("No CPU temperature sensor found via psutil")
            self._temperature_warned = True
        return temperature

    def _cpu_percent(self) -> float | None:
        try:
            import psutil
        except ImportError:
            logger.warning("psutil is unavailable, CPU resources are not read")
            return None
        try:
            return psutil.cpu_percent(interval=None)
        except OSError as exc:
            logger.warning("Error reading CPU utilization via psutil: %s", exc)
            return None

    def _read_temperature(self) -> int | None:
        try:
            import psutil
        except ImportError:
            return None
        try:
            sensors = psutil.sensors_temperatures()
        except (AttributeError, OSError) as exc:
            logger.warning("Error reading CPU temperature via psutil: %s", exc)
            return None
        if not sensors:
            return None

        for chip in _TEMPERATURE_CHIPS:
            entries = sensors.get(chip)
            if not entries:
                continue
            temperature = self._select_temperature(entries)
            if temperature is not None:
                return round(temperature)
        return None

    @staticmethod
    def _select_temperature(entries: list[Any]) -> float | None:
        fallback = None
        for entry in entries:
            current = getattr(entry, "current", None)
            if current is None:
                continue
            label = str(getattr(entry, "label", "") or "").lower()
            if any(marker in label for marker in _TEMPERATURE_LABEL_MARKERS):
                return current
            if fallback is None:
                fallback = current
        return fallback
