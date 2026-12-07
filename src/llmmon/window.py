from PySide6.QtWidgets import QMainWindow
from llmmon.resources.resources_renderer import ResourcesRenderer

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("LLM Monitor")
        self.resize(800, 600)

        # Initialize the resources renderer
        self.renderer = ResourcesRenderer(self)

        # Set the renderer as the central widget
        self.setCentralWidget(self.renderer)
