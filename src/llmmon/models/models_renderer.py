"""Список локальных моделей: запущенные сверху, у каждой кнопка Старт/Стоп."""

import logging

from PySide6.QtCore import (
    QEvent,
    QObject,
    QRunnable,
    Qt,
    QThreadPool,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from llmmon.models.providers.base import Model
from llmmon.models.providers.registry import ModelProviderRegistry

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 1000
SPINNER_INTERVAL_MS = 100
SPINNER_SWEEP = 270  # градусы дуги спиннера

NO_DATA = "—"

_BYTES_PER_GIB = 1024**3

_PLAY_ICON_NAMES = ("media-playback-start",)
_STOP_ICON_NAMES = ("media-playback-stop", "process-stop")
_LOCK_ICON_NAMES = (
    "changes-prevent-symbolic",
    "changes-prevent",
    "system-lock-screen",
)


def _theme_icon(names, glyph, size=20):
    for name in names:
        icon = QIcon.fromTheme(name)
        if not icon.isNull():
            return icon
    return _glyph_icon(glyph, size)


def _glyph_icon(glyph, size=20):
    # Резервная иконка из символа, если нет системной темы иконок.
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setPen(QColor(220, 220, 220))
    font = painter.font()
    font.setPixelSize(int(size * 0.8))
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
    painter.end()
    return QIcon(pixmap)


def _spinner_icon(angle, size=20):
    # Круговая дуга, повёрнутая на angle — анимируется таймером.
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(220, 220, 220), 2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    rect = pixmap.rect().adjusted(2, 2, -2, -2)
    painter.drawArc(rect, angle * 16, SPINNER_SWEEP * 16)
    painter.end()
    return QIcon(pixmap)


class _ModelActionSignals(QObject):
    done = Signal(str, str, bool)


class _ModelActionRunnable(QRunnable):
    """Выполняет start/stop модели в фоновом потоке и сигналит о завершении."""

    def __init__(self, action, source, name):
        super().__init__()
        self._action = action
        self._source = source
        self._name = name
        self.signals = _ModelActionSignals()

    def run(self):
        try:
            ok = bool(self._action())
        except Exception:
            logger.exception("Unexpected error during model action")
            ok = False
        self.signals.done.emit(self._source, self._name, ok)


class ModelsRenderer(QWidget):
    def __init__(self, parent=None, registry=None):
        super().__init__(parent)
        self.registry = registry if registry is not None else ModelProviderRegistry()
        self._last_models: list[tuple[Model, bool]] | None = None
        self._pending: set[tuple[str, str]] = set()
        self._pending_buttons: dict[tuple[str, str], QPushButton] = {}
        self._runnables: dict[tuple[str, str], _ModelActionRunnable] = {}
        self._spinner_angle = 0
        self._play_icon = _theme_icon(_PLAY_ICON_NAMES, "▶")
        self._stop_icon = _theme_icon(_STOP_ICON_NAMES, "■")
        self._lock_icon = _theme_icon(_LOCK_ICON_NAMES, "🔒")
        self.init_ui()
        self._start_polling()
        self._start_spinner()

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.header_label = QLabel(self)
        layout.addWidget(self.header_label)

        self.model_list = QListWidget(self)
        self.model_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        layout.addWidget(self.model_list)

        self.setLayout(layout)
        self.retranslate_ui()

    def retranslate_ui(self):
        self.header_label.setText(self.tr("Local models"))
        # Принудительно перерисовать строки с новыми переводами.
        self._last_models = None
        self._refresh()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)

    def _start_polling(self):
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()
        self._refresh()

    def _start_spinner(self):
        self.spinner_timer = QTimer(self)
        self.spinner_timer.setInterval(SPINNER_INTERVAL_MS)
        self.spinner_timer.timeout.connect(self._advance_spinner)

    def _advance_spinner(self):
        if not self._pending:
            self.spinner_timer.stop()
            return
        self._spinner_angle = (self._spinner_angle + 30) % 360
        icon = _spinner_icon(self._spinner_angle)
        for button in self._pending_buttons.values():
            button.setIcon(icon)

    def _refresh(self):
        try:
            installed = self.registry.list_installed()
            running = self.registry.list_running()
        except Exception:
            logger.exception("Unexpected error reading models")
            installed, running = [], []

        models = self._merge(installed, running)
        if models == self._last_models:
            return
        self._last_models = models
        self._rebuild(models)

    @staticmethod
    def _merge(installed, running):
        """Запущенные модели сверху (независимо от источника), остальные ниже."""
        installed_by_key = {(m.source, m.name): m for m in installed}
        running_keys = {(m.source, m.name) for m in running}

        merged = []
        for model in running:
            installed_model = installed_by_key.get((model.source, model.name))
            size = installed_model.size if installed_model is not None else None
            can_control = model.can_control and (
                installed_model.can_control if installed_model is not None else True
            )
            enriched = Model(
                name=model.name,
                source=model.source,
                size=size,
                vram=model.vram,
                ram=model.ram,
                can_control=can_control,
            )
            merged.append((enriched, True))

        for model in installed:
            if (model.source, model.name) not in running_keys:
                merged.append((model, False))

        return merged

    def _rebuild(self, models):
        self.model_list.clear()
        self._pending_buttons = {}
        for model, running in models:
            item = QListWidgetItem(self.model_list)
            row = self._create_row(model, running)
            self.model_list.setItemWidget(item, row)
            item.setSizeHint(row.sizeHint())

    def _create_row(self, model, running):
        row = QWidget(self.model_list)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 4, 8, 4)

        name_label = QLabel(model.name, row)
        font = name_label.font()
        font.setBold(True)
        name_label.setFont(font)

        source_label = QLabel(self.tr(model.source), row)
        size_label = QLabel(self._format_memory(model.size), row)
        status_label = QLabel(
            self.tr("Running") if running else self.tr("Stopped"), row
        )
        resources_label = QLabel(self._resources_text(model, running), row)

        control = self._make_control(model, running, row)

        layout.addWidget(name_label, 1)
        layout.addWidget(source_label)
        layout.addWidget(size_label)
        layout.addWidget(status_label)
        layout.addWidget(resources_label)
        layout.addWidget(control)
        return row

    def _make_control(self, model, running, parent):
        if not model.can_control:
            lock = QLabel(parent)
            lock.setPixmap(self._lock_icon.pixmap(20, 20))
            lock.setToolTip(
                self.tr("llama.cpp is in single-model mode; start/stop is unavailable")
            )
            lock.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return lock

        button = QPushButton(parent)
        key = self._key(model)
        if key in self._pending:
            button.setIcon(_spinner_icon(self._spinner_angle))
            button.setToolTip(self.tr("Loading…"))
            button.setEnabled(False)
            self._pending_buttons[key] = button
        elif running:
            button.setIcon(self._stop_icon)
            button.setToolTip(self.tr("Stop"))
            button.clicked.connect(
                lambda checked=False, s=model.source, n=model.name: self._stop_model(
                    s, n
                )
            )
        else:
            button.setIcon(self._play_icon)
            button.setToolTip(self.tr("Start"))
            button.clicked.connect(
                lambda checked=False, s=model.source, n=model.name: self._start_model(
                    s, n
                )
            )
        return button

    def _resources_text(self, model, running):
        if not running:
            return ""
        vram = self._format_memory(model.vram)
        ram = self._format_memory(model.ram)
        return self.tr("VRAM: {} RAM: {}").format(vram, ram)

    def _format_memory(self, value):
        if value is None:
            return NO_DATA
        return f"{value / _BYTES_PER_GIB:.1f} {self.tr('GB')}"

    def _start_model(self, source, name):
        self._run_model_action(lambda: self.registry.start(source, name), source, name)

    def _stop_model(self, source, name):
        self._run_model_action(lambda: self.registry.stop(source, name), source, name)

    def _run_model_action(self, action, source, name):
        key = (source, name)
        if key in self._pending:
            return
        self._pending.add(key)
        self.spinner_timer.start()
        if self._last_models is not None:
            self._rebuild(self._last_models)

        runnable = _ModelActionRunnable(action, source, name)
        runnable.signals.done.connect(self._on_action_done)
        self._runnables[key] = runnable
        QThreadPool.globalInstance().start(runnable)

    def _on_action_done(self, source, name, ok):
        key = (source, name)
        self._runnables.pop(key, None)
        self._pending.discard(key)
        if not self._pending:
            self.spinner_timer.stop()
        # Перерисовать кнопку из состояния загрузки в итоговое.
        self._last_models = None
        self._refresh()

    @staticmethod
    def _key(model):
        return (model.source, model.name)
