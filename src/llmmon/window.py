from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from llmmon.language_menu import LanguageMenu
from llmmon.resources.resources_renderer import ResourcesRenderer


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize(800, 600)

        central = QWidget(self)
        layout = QVBoxLayout(central)

        self.resource_renderer = ResourcesRenderer(central)
        layout.addWidget(self.resource_renderer)

        layout.addStretch(1)

        self.setCentralWidget(central)

        self.language_menu = LanguageMenu(self)
        self.menuBar().addMenu(self.language_menu)

        self.retranslate_ui()

    def retranslate_ui(self):
        self.setWindowTitle(self.tr("LLM Monitor"))
        self.language_menu.retranslate_ui()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
