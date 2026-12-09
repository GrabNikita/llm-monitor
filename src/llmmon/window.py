from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from llmmon.models.models_renderer import ModelsRenderer
from llmmon.resources.resources_renderer import ResourcesRenderer
from llmmon.settings_page import SettingsPage
from llmmon.toolbar import ToolBar


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize(800, 600)

        self._stack = QStackedWidget(self)

        self._resources_page = QWidget(self._stack)
        resources_layout = QVBoxLayout(self._resources_page)

        self.resource_renderer = ResourcesRenderer(self._resources_page)
        resources_layout.addWidget(self.resource_renderer)

        self.model_renderer = ModelsRenderer(self._resources_page)
        resources_layout.addWidget(self.model_renderer, 1)

        self._settings_page = SettingsPage(self._stack)

        self._stack.addWidget(self._resources_page)
        self._stack.addWidget(self._settings_page)
        self.setCentralWidget(self._stack)

        self._toolbar = ToolBar(
            self._stack, self._settings_page, self._resources_page, self
        )
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self._toolbar)

        self.retranslate_ui()

    def retranslate_ui(self):
        self.setWindowTitle(self.tr("LLM Monitor"))

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
