import sys

from PySide6.QtWidgets import QApplication

from llmmon import i18n, settings_page
from llmmon.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(i18n.SETTINGS_APP)
    app.setOrganizationName(i18n.SETTINGS_ORG)

    # Применяем сохранённый язык (по умолчанию — английский).
    settings_page.set_language(settings_page.current_language())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
