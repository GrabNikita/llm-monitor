import sys

from PySide6.QtWidgets import QApplication

from llmmon import i18n
from llmmon.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(i18n.SETTINGS_APP)
    app.setOrganizationName(i18n.SETTINGS_ORG)

    # Применяем сохранённый язык (по умолчанию — английский).
    i18n.set_language(i18n.current_language())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
