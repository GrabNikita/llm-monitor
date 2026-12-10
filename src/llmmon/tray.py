"""Системный трей: иконка с загрузкой GPU и числом запущенных моделей."""

import logging

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from llmmon.models.providers.ollama import OllamaProvider
from llmmon.resources.providers.gpu.select import select_gpu_provider

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 2000

ICON_SIZE = 64

NO_DATA = "—"


class TrayIcon(QSystemTrayIcon):
    """Иконка в трее с показателями и меню «Открыть окно»/«Выход»."""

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
        self._model_provider = OllamaProvider()

        self._build_menu()
        self._start_polling()
        self._refresh()
        if self.available:
            self.show()

    def is_available(self) -> bool:
        return self.available

    def _build_menu(self):
        menu = QMenu()

        open_action = QAction(self.tr("Open window"), self)
        open_action.triggered.connect(self._show_window)
        menu.addAction(open_action)

        menu.addSeparator()

        quit_action = QAction(self.tr("Quit"), self)
        quit_action.triggered.connect(self._quit)
        menu.addAction(quit_action)

        self._menu = menu  # держим ссылку, чтобы меню не удалилось сборщиком мусора
        self.setContextMenu(menu)

    def _start_polling(self):
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_INTERVAL_MS)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()

    def _refresh(self):
        try:
            gpu = self._gpu_provider.get_gpu_utilization() if self._gpu_provider else None
            running = self._model_provider.list_running()
        except Exception:
            logger.exception("Unexpected error reading tray data")
            gpu, running = None, []

        self.setIcon(self._render_icon(gpu, len(running)))
        self.setToolTip(self._tooltip_text(gpu, len(running)))

    def _on_color_scheme_changed(self, scheme):
        self._color_scheme = scheme
        self._refresh()

    def _text_color(self):
        # Светлая схема → тёмный текст, тёмная → светлый (как у системных иконок).
        if self._color_scheme == Qt.ColorScheme.Light:
            return QColor(30, 30, 30)
        return QColor(240, 240, 240)

    def _render_icon(self, gpu, running_count):
        pixmap = QPixmap(ICON_SIZE, ICON_SIZE)
        pixmap.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(self._text_color())

        font = painter.font()
        font.setPixelSize(24)
        font.setBold(True)
        painter.setFont(font)

        half = ICON_SIZE // 2
        gpu_text = f"{gpu}%" if gpu is not None else NO_DATA
        painter.drawText(
            QRect(0, 0, ICON_SIZE, half),
            Qt.AlignmentFlag.AlignCenter,
            gpu_text,
        )
        painter.drawText(
            QRect(0, half, ICON_SIZE, half),
            Qt.AlignmentFlag.AlignCenter,
            str(running_count),
        )
        painter.end()
        return QIcon(pixmap)

    def _tooltip_text(self, gpu, running_count):
        gpu_text = f"{gpu}%" if gpu is not None else NO_DATA
        return "\n".join(
            [
                self.tr("LLM Monitor"),
                self.tr("GPU load: {}").format(gpu_text),
                self.tr("Running models: {}").format(running_count),
            ]
        )

    def _show_window(self):
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()

    def _quit(self):
        QApplication.instance().quit()
