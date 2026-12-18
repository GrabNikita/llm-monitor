"""Экспорт статуса (GPU, ОЗУ, CPU, модели) в JSON для расширения GNOME Shell."""

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QTimer

from llmmon.models.providers.registry import ModelProviderRegistry
from llmmon.resources.providers.cpu.select import select_cpu_provider
from llmmon.resources.providers.gpu.select import select_gpu_provider
from llmmon.resources.providers.ram.select import select_ram_provider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000

STATUS_PATH = Path.home() / ".cache" / "llmmon" / "status.json"

NO_DATA = "—"
_MIB_PER_GIB = 1024


def _tr(text: str) -> str:
    return QCoreApplication.translate("StatusExporter", text)


def _format_display(gpu: dict, running_count: int) -> str:
    utilization = gpu.get("utilization")
    util = f"{utilization}%" if utilization is not None else NO_DATA

    vram = _memory_pair_text(
        gpu.get("used_video_memory"), gpu.get("total_video_memory")
    )

    models = QCoreApplication.translate(
        "StatusExporter", "%n model(s)", "", running_count
    )
    return _tr("GPU {} · {} · {}").format(util, vram, models)


def _format_ram_display(ram: dict) -> str:
    memory = _memory_pair_text(ram.get("used_memory"), ram.get("total_memory"))
    swap = _memory_pair_text(ram.get("used_swap"), ram.get("total_swap"))
    return _tr("RAM {} · {}").format(memory, swap)


def _format_cpu_display(cpu: dict) -> str:
    utilization = cpu.get("utilization")
    util = f"{utilization}%" if utilization is not None else NO_DATA
    temperature = cpu.get("temperature")
    temp = f"{temperature} °C" if temperature is not None else NO_DATA
    return _tr("CPU {} · {}").format(util, temp)


def _memory_pair_text(used, total) -> str:
    """Объём «использовано/всего» в ГиБ; если данных нет — прочерк."""
    if used is None or total is None:
        return NO_DATA
    return f"{used / _MIB_PER_GIB:.1f}/{total / _MIB_PER_GIB:.0f} {_tr('GB')}"


def _empty_ram() -> dict:
    return {
        "name": None,
        "used_memory": None,
        "total_memory": None,
        "used_swap": None,
        "total_swap": None,
    }


def _read_ram(ram_provider) -> dict:
    """Показатели ОЗУ и свопа; без провайдера и при сбое — None по всем полям."""
    if ram_provider is None:
        return _empty_ram()
    try:
        return {
            "name": ram_provider.get_name(),
            "used_memory": ram_provider.get_used_memory(),
            "total_memory": ram_provider.get_total_memory(),
            "used_swap": ram_provider.get_used_swap(),
            "total_swap": ram_provider.get_total_swap(),
        }
    except Exception:
        logger.exception("Unexpected error reading RAM provider data")
        return _empty_ram()


def _empty_cpu() -> dict:
    return {
        "name": None,
        "utilization": None,
        "temperature": None,
    }


def _read_cpu(cpu_provider) -> dict:
    """Показатели CPU; без провайдера и при сбое — None по всем полям."""
    if cpu_provider is None:
        return _empty_cpu()
    try:
        return {
            "name": cpu_provider.get_name(),
            "utilization": cpu_provider.get_cpu_utilization(),
            "temperature": cpu_provider.get_temperature(),
        }
    except Exception:
        logger.exception("Unexpected error reading CPU provider data")
        return _empty_cpu()


def collect_status(
    gpu_provider, model_provider, ram_provider=None, cpu_provider=None
) -> dict:
    """Собирает показатели в словарь, сериализуемый в JSON."""
    if gpu_provider is not None:
        gpu = {
            "name": gpu_provider.get_name(),
            "utilization": gpu_provider.get_gpu_utilization(),
            "used_video_memory": gpu_provider.get_used_video_memory(),
            "total_video_memory": gpu_provider.get_total_video_memory(),
        }
    else:
        gpu = {
            "name": None,
            "utilization": None,
            "used_video_memory": None,
            "total_video_memory": None,
        }

    ram = _read_ram(ram_provider)
    cpu = _read_cpu(cpu_provider)
    running = model_provider.list_running() if model_provider is not None else []
    return {
        "gpu": gpu,
        "ram": ram,
        "cpu": cpu,
        "models": {
            "running": len(running),
            "names": [m.name for m in running],
        },
        "display": _format_display(gpu, len(running)),
        "ram_display": _format_ram_display(ram),
        "cpu_display": _format_cpu_display(cpu),
    }


def write_status(payload: dict, path: Path = STATUS_PATH) -> None:
    """Атомарно записывает JSON, чтобы читатель не увидел полузаписанный файл."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(tmp, path)


class StatusExporter(QObject):
    """Периодически пишет статус в JSON-файл для расширения GNOME Shell."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._gpu_provider = select_gpu_provider()
        self._ram_provider = select_ram_provider()
        self._cpu_provider = select_cpu_provider()
        self._model_provider = ModelProviderRegistry()
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._export)
        self._timer.start()
        self._export()

    def apply_gpu_settings(self):
        """Перевыбирает провайдера GPU после изменения настроек."""
        self._gpu_provider = select_gpu_provider()

    def _export(self):
        try:
            payload = collect_status(
                self._gpu_provider,
                self._model_provider,
                self._ram_provider,
                self._cpu_provider,
            )
            write_status(payload)
        except Exception:
            logger.exception("Unexpected error exporting status")
