from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from llmmon.resources.resources_renderer import ResourcesRenderer


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("LLM Monitor")
        self.resize(800, 600)

        central = QWidget(self)
        layout = QVBoxLayout(central)

        self.resource_renderer = ResourcesRenderer(central)
        layout.addWidget(self.resource_renderer)

        layout.addStretch(1)

        self.setCentralWidget(central)
