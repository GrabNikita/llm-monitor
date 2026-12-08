import logging

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from llmmon.resources.providers.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.nvidia_smi_resource_provider import (
    NvidiaSMIResourceProvider,
)
from llmmon.resources.providers.pynvml_resource_provider import PynvmlResourceProvider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000 // 3

TOTAL_VIDEO_MEMORY_LABEL = "Всего видеопамяти"
USED_VIDEO_MEMORY_LABEL = "Используется видеопамяти"
GPU_UTILIZATION_LABEL = "Загрузка GPU"


class ResourcesRenderer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.provider = self._select_available_provider()
        self.total_video_memory = self._read_total_video_memory()
        self.init_ui()
        self._start_polling()

    def _select_available_provider(self) -> BaseResourceProvider | None:
        provider = PynvmlResourceProvider()
        if provider.is_available():
            return provider

        provider = NvidiaSMIResourceProvider()
        if provider.is_available():
            return provider

        logger.warning("Ни один GPU-провайдер недоступен, ресурсы не отображаются")
        return None

    def _read_total_video_memory(self) -> int | None:
        if self.provider is None:
            return None
        return self.provider.get_total_video_memory()

    def init_ui(self):
        layout = QVBoxLayout(self)

        provider_name = self.provider.get_name() if self.provider is not None else "—"
        self.provider_name_label = QLabel(f"Провайдер ресурсов: {provider_name}")
        self.provider_name_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.provider_name_label)

        self.gpu_utilization_label = QLabel(self._gpu_utilization_text(None))
        self.gpu_utilization_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.gpu_utilization_label)

        self.used_video_memory_label = QLabel(self._used_video_memory_text(None))
        self.used_video_memory_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.used_video_memory_label)

        self.total_video_memory_label = QLabel(self._total_video_memory_text())
        self.total_video_memory_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.total_video_memory_label)

        layout.addStretch(1)

        self.setLayout(layout)

    def _total_video_memory_text(self) -> str:
        if self.total_video_memory is None:
            return f"{TOTAL_VIDEO_MEMORY_LABEL}: —"
        return f"{TOTAL_VIDEO_MEMORY_LABEL}: {self.total_video_memory} МБ"

    def _used_video_memory_text(self, used: int | None) -> str:
        if used is None:
            return f"{USED_VIDEO_MEMORY_LABEL}: —"
        return f"{USED_VIDEO_MEMORY_LABEL}: {used} МБ"

    def _gpu_utilization_text(self, value: int | None) -> str:
        if value is None:
            return f"{GPU_UTILIZATION_LABEL}: —"
        return f"{GPU_UTILIZATION_LABEL}: {value} %"

    def _start_polling(self):
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()
        self._refresh()

    def _refresh(self):
        if self.provider is None:
            used = None
            utilization = None
        else:
            try:
                used = self.provider.get_used_video_memory()
                utilization = self.provider.get_gpu_utilization()
            except Exception:
                logger.exception("Неожиданная ошибка чтения данных провайдера")
                used = None
                utilization = None

        self.used_video_memory_label.setText(self._used_video_memory_text(used))
        self.gpu_utilization_label.setText(self._gpu_utilization_text(utilization))
