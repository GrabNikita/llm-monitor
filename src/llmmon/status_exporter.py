"""Экспорт статуса (GPU, модели) в JSON для расширения GNOME Shell."""

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import QObject, QTimer

from llmmon.models.providers.ollama import OllamaProvider
from llmmon.resources.providers.gpu.select import select_gpu_provider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000

STATUS_PATH = Path.home() / ".cache" / "llmmon" / "status.json"


def collect_status(gpu_provider, model_provider) -> dict:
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

    running = model_provider.list_running() if model_provider is not None else []
    return {
        "gpu": gpu,
        "models": {
            "running": len(running),
            "names": [m.name for m in running],
        },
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
        self._model_provider = OllamaProvider()
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._export)
        self._timer.start()
        self._export()

    def _export(self):
        try:
            payload = collect_status(self._gpu_provider, self._model_provider)
            write_status(payload)
        except Exception:
            logger.exception("Unexpected error exporting status")
