from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QSizePolicy, QToolBar, QWidget

_GEAR_THEME_ICONS = ("preferences-system", "settings", "preferences-system-symbolic")
_CLOSE_THEME_ICONS = (
    "window-close",
    "dialog-close",
    "window-close-symbolic",
    "dialog-close-symbolic",
)


class ToolBar(QToolBar):
    """Шапка окна: шестерёнка/крестик для переключения страниц."""

    def __init__(self, stack, settings_page, resources_page, parent=None):
        super().__init__(parent)
        self._stack = stack
        self._settings_page = settings_page
        self._resources_page = resources_page
        self.setMovable(False)
        self.setFloatable(False)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self._build()
        self.retranslate_ui()

    def _build(self):
        spacer = QWidget(self)
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.addWidget(spacer)

        self.settings_action = QAction(self)
        self.settings_action.triggered.connect(self._toggle_settings)
        self.addAction(self.settings_action)
        # Иконка и подсказка зависят от текущей страницы; обновляем по смене страницы.
        self._stack.currentChanged.connect(self._update_action_icon)
        self._update_action_icon()

    def _theme_icon(self, names: tuple[str, ...]) -> QIcon | None:
        for name in names:
            icon = QIcon.fromTheme(name)
            if not icon.isNull():
                return icon
        return None

    def _gear_icon(self) -> QIcon:
        return self._theme_icon(_GEAR_THEME_ICONS) or self._glyph_icon("⚙")

    def _close_icon(self) -> QIcon:
        return self._theme_icon(_CLOSE_THEME_ICONS) or self._glyph_icon("✕")

    @staticmethod
    def _glyph_icon(glyph: str, size: int = 64) -> QIcon:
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

    def _toggle_settings(self):
        # Кнопка переключает страницы: ресурсы <-> настройки.
        if self._stack.currentWidget() is self._settings_page:
            self._stack.setCurrentWidget(self._resources_page)
        else:
            self._stack.setCurrentWidget(self._settings_page)

    def _update_action_icon(self):
        # На странице настроек — крестик закрытия, иначе — шестерёнка.
        on_settings = self._stack.currentWidget() is self._settings_page
        icon = self._close_icon() if on_settings else self._gear_icon()
        self.settings_action.setIcon(icon)
        self._update_action_tooltip()

    def _update_action_tooltip(self):
        if self._stack.currentWidget() is self._settings_page:
            self.settings_action.setText(self.tr("Close settings"))
            self.settings_action.setToolTip(self.tr("Close settings"))
        else:
            self.settings_action.setText(self.tr("Settings"))
            self.settings_action.setToolTip(self.tr("Settings"))

    def retranslate_ui(self):
        self._update_action_tooltip()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
