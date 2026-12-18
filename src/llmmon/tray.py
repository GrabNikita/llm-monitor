"""Системный трей: в центре иконки — загрузка GPU, кольцом — занятость VRAM."""

import logging

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QGuiApplication,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from llmmon.models.providers.registry import ModelProviderRegistry
from llmmon.resources.providers.cpu.select import select_cpu_provider
from llmmon.resources.providers.gpu.select import select_gpu_provider
from llmmon.resources.providers.ram.select import select_ram_provider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 2000

ICON_SIZE = 128

NO_DATA = "—"

_MIB_PER_GIB = 1024


class TrayIcon(QSystemTrayIcon):
    """Иконка: в центре — загрузка GPU, кольцом — занятость VRAM; детали в tooltip."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self._window = window
        self.available = QSystemTrayIcon.isSystemTrayAvailable()
        if not self.available:
            logger.warning("System tray is unavailable")

        self._color_scheme = QGuiApplication.styleHints().colorScheme()
        QGuiApplication.styleHints().colorSchemeChanged.connect(
            self._on_color_scheme_changed
        )

        self._gpu_provider = select_gpu_provider()
        self._ram_provider = select_ram_provider()
        self._cpu_provider = select_cpu_provider()
        self._model_provider = ModelProviderRegistry()

        self._build_menu()
        self._start_polling()
        self._refresh()
        if self.available:
            self.show()

    def is_available(self) -> bool:
        return self.available

    def apply_gpu_settings(self):
        """Перевыбирает провайдера GPU после изменения настроек."""
        self._gpu_provider = select_gpu_provider()
        self._refresh()

    def _build_menu(self):
        menu = QMenu()

        # Все ресурсы GPU одной строкой: загрузка · температура · VRAM (GB)
        self._gpu_action = menu.addAction("")
        self._gpu_action.setEnabled(False)

        # Ресурсы ОЗУ и свопа одной строкой: ОЗУ (GB) · своп (GB)
        self._ram_action = menu.addAction("")
        self._ram_action.setEnabled(False)

        # Ресурсы CPU одной строкой: загрузка · температура
        self._cpu_action = menu.addAction("")
        self._cpu_action.setEnabled(False)

        menu.addSeparator()

        self._open_action = QAction(self.tr("Open window"), self)
        self._open_action.triggered.connect(self._show_window)
        menu.addAction(self._open_action)

        self._quit_action = QAction(self.tr("Quit"), self)
        self._quit_action.triggered.connect(self._quit)
        menu.addAction(self._quit_action)

        self._menu = menu  # держим ссылку, чтобы меню не удалилось сборщиком мусора
        self.setContextMenu(menu)

    def _start_polling(self):
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()

    def _refresh(self):
        try:
            provider = self._gpu_provider
            gpu = provider.get_gpu_utilization() if provider else None
            used = provider.get_used_video_memory() if provider else None
            total = provider.get_total_video_memory() if provider else None
            temperature = provider.get_temperature() if provider else None
            running = self._model_provider.list_running()
        except Exception:
            logger.exception("Unexpected error reading tray data")
            gpu, used, total, temperature, running = None, None, None, None, []

        ram = self._read_ram_data()
        cpu = self._read_cpu_data()

        vram_percent = self._video_memory_percent(used, total)
        self.setIcon(self._render_icon(gpu, vram_percent))
        self.setToolTip(
            self._tooltip_text(gpu, used, total, temperature, len(running), cpu)
        )
        self._update_menu_texts(gpu, used, total, temperature, ram, cpu)

    def _read_cpu_data(self) -> tuple[int | None, int | None]:
        """CPU: (загрузка %, температура °C)."""
        provider = self._cpu_provider
        if provider is None:
            return None, None
        try:
            return (
                provider.get_cpu_utilization(),
                provider.get_temperature(),
            )
        except Exception:
            logger.exception("Unexpected error reading CPU provider data")
            return None, None

    def _read_ram_data(self) -> tuple[int | None, ...]:
        """ОЗУ и своп: (использовано, всего, своп используется, своп всего)."""
        provider = self._ram_provider
        if provider is None:
            return None, None, None, None
        try:
            return (
                provider.get_used_memory(),
                provider.get_total_memory(),
                provider.get_used_swap(),
                provider.get_total_swap(),
            )
        except Exception:
            logger.exception("Unexpected error reading RAM provider data")
            return None, None, None, None

    def _update_menu_texts(self, gpu, used, total, temperature, ram, cpu):
        self._gpu_action.setText(self._gpu_line_text(gpu, used, total, temperature))
        self._ram_action.setText(self._ram_line_text(*ram))
        self._cpu_action.setText(self._cpu_line_text(*cpu))
        # QAction не получает LanguageChange, поэтому переводим тексты кнопок тут.
        open_text = self.tr("Open window")
        if self._open_action.text() != open_text:
            self._open_action.setText(open_text)
        quit_text = self.tr("Quit")
        if self._quit_action.text() != quit_text:
            self._quit_action.setText(quit_text)

    @staticmethod
    def _video_memory_percent(used, total):
        if used is None or total is None or total <= 0:
            return None
        return round(used / total * 100)

    def _gpu_line_text(self, gpu, used, total, temperature):
        gpu_text = f"{gpu}%" if gpu is not None else NO_DATA
        return self.tr("GPU: {} · {} · {}").format(
            gpu_text,
            self._temperature_text(temperature),
            self._memory_pair_text(used, total),
        )

    def _ram_line_text(self, used, total, swap_used, swap_total):
        return self.tr("RAM: {} · {}").format(
            self._memory_pair_text(used, total),
            self._memory_pair_text(swap_used, swap_total),
        )

    def _cpu_line_text(self, utilization, temperature):
        utilization_text = f"{utilization}%" if utilization is not None else NO_DATA
        return self.tr("CPU: {} · {}").format(
            utilization_text,
            self._temperature_text(temperature),
        )

    @staticmethod
    def _temperature_text(temperature):
        if temperature is None:
            return NO_DATA
        return f"{temperature} °C"

    def _on_color_scheme_changed(self, scheme):
        self._color_scheme = scheme
        self._refresh()

    def _text_color(self):
        if self._color_scheme == Qt.ColorScheme.Light:
            return QColor(30, 30, 30)
        return QColor(240, 240, 240)

    def _render_icon(self, gpu, vram_percent):
        pixmap = QPixmap(ICON_SIZE, ICON_SIZE)
        pixmap.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        color = self._text_color()
        track_color = QColor(color)
        track_color.setAlpha(120)

        margin = 8
        pen_width = 12
        rect = pixmap.rect().adjusted(margin, margin, -margin, -margin)

        painter.setPen(QPen(track_color, pen_width))
        painter.drawEllipse(rect)

        if vram_percent is not None:
            progress_pen = QPen(color, pen_width)
            progress_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(progress_pen)
            span = int(-vram_percent / 100 * 360 * 16)
            painter.drawArc(rect, 90 * 16, span)

        painter.setPen(color)
        font = painter.font()
        text = str(gpu) if gpu is not None else NO_DATA
        if len(text) == 1:
            font.setPixelSize(92)
        elif len(text) == 2:
            font.setPixelSize(76)
        else:
            font.setPixelSize(60)
        font.setWeight(QFont.Weight.Medium)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
        return QIcon(pixmap)

    def _tooltip_text(self, gpu, used, total, temperature, running_count, cpu):
        gpu_text = f"{gpu}%" if gpu is not None else NO_DATA
        cpu_utilization, cpu_temperature = cpu
        cpu_text = f"{cpu_utilization}%" if cpu_utilization is not None else NO_DATA
        return "\n".join(
            [
                self.tr("LLM Monitor"),
                self.tr("GPU load: {}").format(gpu_text),
                self.tr("GPU temperature: {}").format(
                    self._temperature_text(temperature)
                ),
                self.tr("VRAM: {}").format(self._memory_pair_text(used, total)),
                self.tr("CPU: {} · {}").format(
                    cpu_text,
                    self._temperature_text(cpu_temperature),
                ),
                self.tr("Running models: {}").format(running_count),
            ]
        )

    def _memory_pair_text(self, used, total):
        """Объём «использовано/всего» в ГиБ; если данных нет — прочерк."""
        if used is None or total is None:
            return NO_DATA
        return f"{used / _MIB_PER_GIB:.1f}/{total / _MIB_PER_GIB:.0f} {self.tr('GB')}"

    def _show_window(self):
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()

    def _quit(self):
        QApplication.instance().quit()
