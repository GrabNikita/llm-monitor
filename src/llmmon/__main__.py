import sys

from PySide6.QtWidgets import QApplication

from llmmon import i18n
from llmmon.settings import settings_page
from llmmon.status_exporter import StatusExporter
from llmmon.tray import TrayIcon
from llmmon.window import MainWindow
from llmmon.window_watcher import ShowWindowWatcher


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(i18n.SETTINGS_APP)
    app.setOrganizationName(i18n.SETTINGS_ORG)

    # Применяем сохранённый язык (по умолчанию — английский).
    settings_page.set_language(settings_page.current_language())

    window = MainWindow()
    window.show()

    tray = TrayIcon(window)
    if tray.is_available():
        window.enable_tray()
    window.tray = tray  # держим ссылку, чтобы иконка не удалилась сборщиком мусора

    window.status_exporter = StatusExporter(window)
    window.show_window_watcher = ShowWindowWatcher(window)

    # Изменения настроек GPU применяются сразу: провайдер перевыбирается
    # в трее и экспортере статуса, а в главном окне ещё и меняется видимость.
    gpu_settings = window.settings_page.gpu_widget.gpu_settings
    gpu_settings.changed.connect(tray.apply_gpu_settings)
    gpu_settings.changed.connect(window.status_exporter.apply_gpu_settings)
    gpu_settings.changed.connect(window.resource_renderer.gpu_widget.apply_gpu_settings)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
