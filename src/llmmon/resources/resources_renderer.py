import logging

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from llmmon.resources.providers.gpu.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.gpu.nvidia_smi_resource_provider import (
    NvidiaSMIResourceProvider,
)
from llmmon.resources.providers.gpu.pynvml_resource_provider import (
    PynvmlResourceProvider,
)

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000 // 3

NO_DATA = "—"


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

        logger.warning("No GPU resource provider is available, resources are hidden")
        return None

    def _read_total_video_memory(self) -> int | None:
        if self.provider is None:
            return None
        return self.provider.get_total_video_memory()

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.provider_name_label = QLabel(self)
        self.provider_name_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.provider_name_label)

        self.gpu_utilization_label = QLabel(self)
        self.gpu_utilization_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.gpu_utilization_label)

        self.used_video_memory_label = QLabel(self)
        self.used_video_memory_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.used_video_memory_label)

        self.total_video_memory_label = QLabel(self)
        self.total_video_memory_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.total_video_memory_label)

        layout.addStretch(1)

        self.setLayout(layout)
        self.retranslate_ui()

    def retranslate_ui(self):
        self.provider_name_label.setText(self._provider_name_text())
        self.total_video_memory_label.setText(self._total_video_memory_text())
        self._refresh()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)

    def _provider_name_text(self) -> str:
        name = self.provider.get_name() if self.provider is not None else NO_DATA
        return self.tr("GPU resource provider: {}").format(self.tr(name))

    def _total_video_memory_text(self) -> str:
        if self.total_video_memory is None:
            value = NO_DATA
        else:
            value = f"{self.total_video_memory} {self.tr('MB')}"
        return self.tr("Total video memory: {}").format(value)

    def _used_video_memory_text(self, used: int | None) -> str:
        if used is None:
            value = NO_DATA
        else:
            value = f"{used} {self.tr('MB')}"
        return self.tr("Used video memory: {}").format(value)

    def _gpu_utilization_text(self, value: int | None) -> str:
        if value is None:
            text = NO_DATA
        else:
            text = f"{value} %"
        return self.tr("GPU utilization: {}").format(text)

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
                logger.exception("Unexpected error reading provider data")
                used = None
                utilization = None

        self.used_video_memory_label.setText(self._used_video_memory_text(used))
        self.gpu_utilization_label.setText(self._gpu_utilization_text(utilization))
