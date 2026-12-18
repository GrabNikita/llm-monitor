"""Настройки ресурсов GPU: хранение, провайдеры, уведомления и виджет раздела."""

from PySide6.QtCore import QEvent, QObject, QSettings, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from llmmon import i18n

SHOW_IN_WINDOW_KEY = "gpu/show_in_window"
SHOW_UTILIZATION_KEY = "gpu/show_utilization_in_window"
SHOW_TEMPERATURE_KEY = "gpu/show_temperature_in_window"
SHOW_USED_VIDEO_MEMORY_KEY = "gpu/show_used_video_memory_in_window"
SHOW_TOTAL_VIDEO_MEMORY_KEY = "gpu/show_total_video_memory_in_window"
PREFERRED_PROVIDER_KEY = "gpu/preferred_provider"

DEFAULT_SHOW_IN_WINDOW = True
DEFAULT_SHOW_METRIC = True


def _bool_setting(key: str, default: bool) -> bool:
    value = QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP).value(key, default)
    return bool(value)


def _set_bool_setting(key: str, value: bool) -> None:
    QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP).setValue(key, value)


def show_gpu_in_window() -> bool:
    """Показывать ли ресурсы GPU в главном окне (по умолчанию — да)."""
    return _bool_setting(SHOW_IN_WINDOW_KEY, DEFAULT_SHOW_IN_WINDOW)


def set_show_gpu_in_window(show: bool) -> None:
    """Сохраняет решение о показе ресурсов GPU в главном окне."""
    _set_bool_setting(SHOW_IN_WINDOW_KEY, show)


def show_gpu_utilization_in_window() -> bool:
    """Показывать ли загрузку GPU в главном окне (по умолчанию — да)."""
    return _bool_setting(SHOW_UTILIZATION_KEY, DEFAULT_SHOW_METRIC)


def set_show_gpu_utilization_in_window(show: bool) -> None:
    """Сохраняет решение о показе загрузки GPU в главном окне."""
    _set_bool_setting(SHOW_UTILIZATION_KEY, show)


def show_gpu_temperature_in_window() -> bool:
    """Показывать ли температуру GPU в главном окне (по умолчанию — да)."""
    return _bool_setting(SHOW_TEMPERATURE_KEY, DEFAULT_SHOW_METRIC)


def set_show_gpu_temperature_in_window(show: bool) -> None:
    """Сохраняет решение о показе температуры GPU в главном окне."""
    _set_bool_setting(SHOW_TEMPERATURE_KEY, show)


def show_gpu_used_video_memory_in_window() -> bool:
    """Показывать ли используемую видеопамять в главном окне (по умолчанию — да)."""
    return _bool_setting(SHOW_USED_VIDEO_MEMORY_KEY, DEFAULT_SHOW_METRIC)


def set_show_gpu_used_video_memory_in_window(show: bool) -> None:
    """Сохраняет решение о показе используемой видеопамяти в главном окне."""
    _set_bool_setting(SHOW_USED_VIDEO_MEMORY_KEY, show)


def show_gpu_total_video_memory_in_window() -> bool:
    """Показывать ли общий объём видеопамяти в главном окне (по умолчанию — да)."""
    return _bool_setting(SHOW_TOTAL_VIDEO_MEMORY_KEY, DEFAULT_SHOW_METRIC)


def set_show_gpu_total_video_memory_in_window(show: bool) -> None:
    """Сохраняет решение о показе общего объёма видеопамяти в главном окне."""
    _set_bool_setting(SHOW_TOTAL_VIDEO_MEMORY_KEY, show)


def preferred_gpu_provider() -> str:
    """Имя предпочтительного провайдера GPU; пустая строка — автовыбор."""
    value = QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP).value(
        PREFERRED_PROVIDER_KEY, ""
    )
    return str(value)


def set_preferred_gpu_provider(name: str) -> None:
    """Сохраняет имя предпочтительного провайдера GPU."""
    QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP).setValue(
        PREFERRED_PROVIDER_KEY, name
    )


class GpuSettings(QObject):
    """Логика раздела GPU: провайдеры, хранение и уведомления об изменениях."""

    changed = Signal()

    def available_providers(self) -> list[str]:
        # Ленивый импорт: select сам импортирует этот модуль.
        from llmmon.resources.providers.gpu.select import available_gpu_providers

        return [provider.get_name() for provider in available_gpu_providers()]

    def preferred_gpu_provider(self) -> str:
        return preferred_gpu_provider()

    def set_preferred_gpu_provider(self, name: str) -> None:
        if name == preferred_gpu_provider():
            return
        set_preferred_gpu_provider(name)
        self.changed.emit()

    def show_gpu_in_window(self) -> bool:
        return show_gpu_in_window()

    def set_show_gpu_in_window(self, show: bool) -> None:
        set_show_gpu_in_window(show)
        self.changed.emit()

    def show_gpu_utilization_in_window(self) -> bool:
        return show_gpu_utilization_in_window()

    def set_show_gpu_utilization_in_window(self, show: bool) -> None:
        set_show_gpu_utilization_in_window(show)
        self.changed.emit()

    def show_gpu_temperature_in_window(self) -> bool:
        return show_gpu_temperature_in_window()

    def set_show_gpu_temperature_in_window(self, show: bool) -> None:
        set_show_gpu_temperature_in_window(show)
        self.changed.emit()

    def show_gpu_used_video_memory_in_window(self) -> bool:
        return show_gpu_used_video_memory_in_window()

    def set_show_gpu_used_video_memory_in_window(self, show: bool) -> None:
        set_show_gpu_used_video_memory_in_window(show)
        self.changed.emit()

    def show_gpu_total_video_memory_in_window(self) -> bool:
        return show_gpu_total_video_memory_in_window()

    def set_show_gpu_total_video_memory_in_window(self, show: bool) -> None:
        set_show_gpu_total_video_memory_in_window(show)
        self.changed.emit()


class GpuSettingWidget(QWidget):
    """Рендер раздела GPU: провайдер, общий показ и показ отдельных показателей."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.gpu_settings = GpuSettings(self)
        self._metric_checkboxes = []
        self.init_ui()
        self.load_settings()
        self.retranslate_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Первым — выбор предпочтительного провайдера GPU.
        form = QFormLayout()
        layout.addLayout(form)

        self.provider_label = QLabel(self)
        self.provider_combo = QComboBox(self)
        form.addRow(self.provider_label, self.provider_combo)

        self._fill_provider_combo()

        # Показывать ли ресурсы GPU в главном окне.
        self.show_gpu_checkbox = QCheckBox(self)
        self.show_gpu_checkbox.toggled.connect(self.gpu_settings.set_show_gpu_in_window)
        layout.addWidget(self.show_gpu_checkbox)

        # Отдельные показатели виджета ресурсов GPU в главном окне.
        self.show_gpu_utilization_checkbox = self._add_metric_checkbox(
            layout,
            "Show GPU utilization",
            self.gpu_settings.show_gpu_utilization_in_window,
            self.gpu_settings.set_show_gpu_utilization_in_window,
        )
        self.show_gpu_temperature_checkbox = self._add_metric_checkbox(
            layout,
            "Show GPU temperature",
            self.gpu_settings.show_gpu_temperature_in_window,
            self.gpu_settings.set_show_gpu_temperature_in_window,
        )
        self.show_gpu_used_video_memory_checkbox = self._add_metric_checkbox(
            layout,
            "Show used video memory",
            self.gpu_settings.show_gpu_used_video_memory_in_window,
            self.gpu_settings.set_show_gpu_used_video_memory_in_window,
        )
        self.show_gpu_total_video_memory_checkbox = self._add_metric_checkbox(
            layout,
            "Show total video memory",
            self.gpu_settings.show_gpu_total_video_memory_in_window,
            self.gpu_settings.set_show_gpu_total_video_memory_in_window,
        )

        layout.addStretch(1)

    def _add_metric_checkbox(self, layout, source, getter, setter):
        checkbox = QCheckBox(self)
        checkbox.toggled.connect(setter)
        layout.addWidget(checkbox)
        self._metric_checkboxes.append((checkbox, source, getter))
        return checkbox

    def _fill_provider_combo(self):
        providers = self.gpu_settings.available_providers()
        for name in providers:
            # В combo храним имя провайдера как itemData.
            self.provider_combo.addItem(name, name)

        if not providers:
            # Нет доступных провайдеров — выбор недоступен, остаётся автовыбор.
            self.provider_combo.setEnabled(False)
            return

        preferred = self.gpu_settings.preferred_gpu_provider()
        index = max(self.provider_combo.findData(preferred), 0)
        self.provider_combo.blockSignals(True)
        self.provider_combo.setCurrentIndex(index)
        self.provider_combo.blockSignals(False)
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)

    def load_settings(self):
        # Чекбоксы ставим без испускания сигнала: это загрузка, а не изменение.
        self.show_gpu_checkbox.blockSignals(True)
        self.show_gpu_checkbox.setChecked(self.gpu_settings.show_gpu_in_window())
        self.show_gpu_checkbox.blockSignals(False)

        for checkbox, _, getter in self._metric_checkboxes:
            checkbox.blockSignals(True)
            checkbox.setChecked(getter())
            checkbox.blockSignals(False)

    def retranslate_ui(self):
        self.provider_label.setText(self.tr("Preferred GPU provider"))
        self.show_gpu_checkbox.setText(self.tr("Show GPU resources in the main window"))
        for checkbox, source, _ in self._metric_checkboxes:
            checkbox.setText(self.tr(source))

    def _on_provider_changed(self, index):
        name = self.provider_combo.itemData(index)
        if name:
            self.gpu_settings.set_preferred_gpu_provider(name)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
