import sys

from PySide6.QtWidgets import QApplication

from llmmon import i18n, settings_page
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

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
