from PySide6.QtCore import QEvent
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu

from llmmon import i18n


class LanguageMenu(QMenu):
    """Меню выбора языка (EN/RU); выбор хранится через модуль i18n."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._actions = {}
        self._build_menu()
        self.retranslate_ui()

    def _build_menu(self):
        group = QActionGroup(self)
        group.setExclusive(True)

        for code, label in i18n.SUPPORTED_LANGUAGES.items():
            action = QAction(label, self, checkable=True)
            action.setData(code)
            action.triggered.connect(lambda checked, c=code: i18n.set_language(c))
            group.addAction(action)
            self.addAction(action)
            self._actions[code] = action

    def retranslate_ui(self):
        self.setTitle(self.tr("Language"))
        self._sync_checked()

    def _sync_checked(self):
        current = i18n.current_language()
        for code, action in self._actions.items():
            action.setChecked(code == current)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
