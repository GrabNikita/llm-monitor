import logging

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from llmmon.resources.providers.gpu.base_resource_provider import BaseResourceProvider
from llmmon.resources.providers.gpu.select import select_gpu_provider
from llmmon.resources.providers.ram.select import select_ram_provider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000 // 3

NO_DATA = "—"


class ResourcesRenderer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.provider = self._select_available_provider()
        self.total_video_memory = self._read_total_video_memory()
        self.ram_provider = select_ram_provider()
        self.total_memory = self._read_total_memory()
        self.total_swap = self._read_total_swap()
        self.init_ui()
        self._start_polling()

    def _select_available_provider(self) -> BaseResourceProvider | None:
        return select_gpu_provider()

    def _read_total_video_memory(self) -> int | None:
        if self.provider is None:
            return None
        return self.provider.get_total_video_memory()

    def _read_total_memory(self) -> int | None:
        if self.ram_provider is None:
            return None
        return self.ram_provider.get_total_memory()

    def _read_total_swap(self) -> int | None:
        if self.ram_provider is None:
            return None
        return self.ram_provider.get_total_swap()

    def init_ui(self):
        layout = QHBoxLayout(self)

        gpu_column = QVBoxLayout()
        self.provider_name_label = self._add_label(gpu_column)
        self.gpu_utilization_label = self._add_label(gpu_column)
        self.gpu_temperature_label = self._add_label(gpu_column)
        self.used_video_memory_label = self._add_label(gpu_column)
        self.total_video_memory_label = self._add_label(gpu_column)
        gpu_column.addStretch(1)

        ram_column = QVBoxLayout()
        self.ram_provider_name_label = self._add_label(ram_column)
        self.ram_used_memory_label = self._add_label(ram_column)
        self.ram_total_memory_label = self._add_label(ram_column)
        self.ram_used_swap_label = self._add_label(ram_column)
        self.ram_total_swap_label = self._add_label(ram_column)
        self.ram_temperature_label = self._add_label(ram_column)
        ram_column.addStretch(1)

        layout.addLayout(gpu_column, 1)
        layout.addLayout(ram_column, 1)

        self.setLayout(layout)
        self.retranslate_ui()

    @staticmethod
    def _make_label() -> QLabel:
        label = QLabel()
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return label

    def _add_label(self, column: QVBoxLayout) -> QLabel:
        label = self._make_label()
        column.addWidget(label)
        return label

    def retranslate_ui(self):
        self.provider_name_label.setText(self._provider_name_text())
        self.total_video_memory_label.setText(self._total_video_memory_text())
        self.ram_provider_name_label.setText(self._ram_provider_name_text())
        self.ram_total_memory_label.setText(self._total_memory_text())
        self.ram_total_swap_label.setText(self._total_swap_text())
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

    def _gpu_temperature_text(self, value: int | None) -> str:
        if value is None:
            text = NO_DATA
        else:
            text = f"{value} °C"
        return self.tr("GPU temperature: {}").format(text)

    def _ram_provider_name_text(self) -> str:
        name = (
            self.ram_provider.get_name() if self.ram_provider is not None else NO_DATA
        )
        return self.tr("RAM resource provider: {}").format(self.tr(name))

    def _total_memory_text(self) -> str:
        if self.total_memory is None:
            value = NO_DATA
        else:
            value = f"{self.total_memory} {self.tr('MB')}"
        return self.tr("Total memory: {}").format(value)

    def _used_memory_text(self, used: int | None) -> str:
        if used is None:
            value = NO_DATA
        else:
            value = f"{used} {self.tr('MB')}"
        return self.tr("Used memory: {}").format(value)

    def _total_swap_text(self) -> str:
        if self.total_swap is None:
            value = NO_DATA
        else:
            value = f"{self.total_swap} {self.tr('MB')}"
        return self.tr("Total swap: {}").format(value)

    def _used_swap_text(self, used: int | None) -> str:
        if used is None:
            value = NO_DATA
        else:
            value = f"{used} {self.tr('MB')}"
        return self.tr("Used swap: {}").format(value)

    def _ram_temperature_text(self, value: int | None) -> str:
        if value is None:
            text = NO_DATA
        else:
            text = f"{value} °C"
        return self.tr("RAM temperature: {}").format(text)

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
            temperature = None
        else:
            try:
                used = self.provider.get_used_video_memory()
                utilization = self.provider.get_gpu_utilization()
                temperature = self.provider.get_temperature()
            except Exception:
                logger.exception("Unexpected error reading provider data")
                used = None
                utilization = None
                temperature = None

        self.used_video_memory_label.setText(self._used_video_memory_text(used))
        self.gpu_utilization_label.setText(self._gpu_utilization_text(utilization))
        self.gpu_temperature_label.setText(self._gpu_temperature_text(temperature))

        ram_used, ram_temperature, ram_used_swap = self._read_ram_data()
        self.ram_used_memory_label.setText(self._used_memory_text(ram_used))
        self.ram_used_swap_label.setText(self._used_swap_text(ram_used_swap))
        self.ram_temperature_label.setText(self._ram_temperature_text(ram_temperature))

    def _read_ram_data(self) -> tuple[int | None, int | None, int | None]:
        if self.ram_provider is None:
            return None, None, None
        try:
            return (
                self.ram_provider.get_used_memory(),
                self.ram_provider.get_temperature(),
                self.ram_provider.get_used_swap(),
            )
        except Exception:
            logger.exception("Unexpected error reading RAM provider data")
            return None, None, None
