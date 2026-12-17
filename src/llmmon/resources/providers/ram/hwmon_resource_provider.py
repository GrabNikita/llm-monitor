"""Провайдер температуры ОЗУ через Linux hwmon (/sys/class/hwmon).

Датчик температуры есть только у DIMM с on-die сенсором в SPD-микросхеме
(DDR4/DDR5); ядро представляет его драйверами hwmon spd5118/ee1004. У большинства
потребительских модулей датчика нет — тогда провайдер деградирует в None,
и UI показывает «—».
"""

import logging
from pathlib import Path

from llmmon.resources.providers.ram.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

_HWMON_ROOT = Path("/sys/class/hwmon")

# Имена hwmon-драйверов, за которыми скрывается датчик температуры DIMM
_RAM_DRIVER_NAMES = {"spd5118", "ee1004", "dimm"}

# Маркеры в temp*_label, подтверждающие, что датчик относится к ОЗУ
_RAM_LABEL_MARKERS = ("dimm", "ram", "spd")

_MILLIGRADE_TO_DEGREE = 1000


class HwmonResourceProvider(BaseResourceProvider):
    """Температура ОЗУ из /sys/class/hwmon.

    Объём/занятая память через hwmon недоступны — соответствующие методы
    возвращают None (эту роль играет провайдер на psutil).
    """

    def __init__(self, hwmon_root: Path = _HWMON_ROOT):
        self._hwmon_root = hwmon_root
        self._warned = False

    def is_available(self) -> bool:
        return self.get_temperature() is not None

    def get_name(self) -> str:
        return "hwmon"

    def get_total_memory(self) -> int | None:
        return None

    def get_used_memory(self) -> int | None:
        return None

    def get_total_swap(self) -> int | None:
        return None

    def get_used_swap(self) -> int | None:
        return None

    def get_temperature(self) -> int | None:
        temperature = self._scan()
        if temperature is None and not self._warned:
            logger.warning("No RAM temperature sensor found in hwmon")
            self._warned = True
        return temperature

    def _scan(self) -> int | None:
        try:
            hwmon_dirs = sorted(self._hwmon_root.iterdir())
        except OSError:
            return None

        for hwmon_dir in hwmon_dirs:
            if not hwmon_dir.is_dir():
                continue
            driver_name = self._read_text(hwmon_dir / "name")
            if driver_name is None or driver_name.strip() not in _RAM_DRIVER_NAMES:
                continue
            temperature = self._read_ram_temp(hwmon_dir)
            if temperature is not None:
                return temperature
        return None

    def _read_ram_temp(self, hwmon_dir: Path) -> int | None:
        for temp_input in sorted(hwmon_dir.glob("temp*_input")):
            label_path = hwmon_dir / temp_input.name.replace("_input", "_label")
            label = self._read_text(label_path)
            if label is not None and not any(
                marker in label.lower() for marker in _RAM_LABEL_MARKERS
            ):
                continue
            value = self._read_text(temp_input)
            if value is None:
                continue
            try:
                return int(value.strip()) // _MILLIGRADE_TO_DEGREE
            except ValueError:
                continue
        return None

    @staticmethod
    def _read_text(path: Path) -> str | None:
        try:
            return path.read_text()
        except OSError:
            return None
