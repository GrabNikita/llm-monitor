from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QSizePolicy, QStackedWidget, QToolBar, QWidget

_GEAR_THEME_ICONS = ("preferences-system", "settings", "preferences-system-symbolic")


class ToolBar(QToolBar):
    """Шапка окна: кнопка-шестерёнка для переключения страниц."""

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
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.addWidget(spacer)

        self.settings_action = QAction(self)
        self.settings_action.setIcon(self._gear_icon())
        self.settings_action.triggered.connect(self._toggle_settings)
        self.addAction(self.settings_action)

    def _gear_icon(self) -> QIcon:
        for name in _GEAR_THEME_ICONS:
            icon = QIcon.fromTheme(name)
            if not icon.isNull():
                return icon
        return self._glyph_icon("⚙")

    @staticmethod
    def _glyph_icon(glyph: str, size: int = 64) -> QIcon:
        # Резервная иконка-шестерёнка из символа, если нет системной темы иконок.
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
        # Шестерёнка переключает страницы: ресурсы <-> настройки.
        if self._stack.currentWidget() is self._settings_page:
            self._stack.setCurrentWidget(self._resources_page)
        else:
            self._stack.setCurrentWidget(self._settings_page)

    def retranslate_ui(self):
        self.settings_action.setText(self.tr("Settings"))
        self.settings_action.setToolTip(self.tr("Settings"))

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
