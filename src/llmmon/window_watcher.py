"""Слежение за запросом «показать окно» от расширения GNOME Shell."""

import logging
from pathlib import Path

from PySide6.QtCore import QObject, QTimer

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 500

SHOW_REQUEST_PATH = Path.home() / ".cache" / "llmmon" / "show-window"


class ShowWindowWatcher(QObject):
    """Показывает окно, когда расширение GNOME Shell создаёт файл-запрос."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self._window = window
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._check)
        self._timer.start()

    def _check(self):
        try:
            if not SHOW_REQUEST_PATH.exists():
                return
            SHOW_REQUEST_PATH.unlink()
        except OSError:
            logger.warning("Could not handle show-window request", exc_info=True)
            return
        self._show_window()

    def _show_window(self):
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()
