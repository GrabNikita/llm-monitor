from PySide6.QtCore import QEvent, QSettings
from PySide6.QtWidgets import (
    QButtonGroup,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from llmmon import i18n

LANGUAGE_KEY = "language"


def current_language() -> str:
    """Возвращает сохранённый язык или английский по умолчанию."""
    settings = QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP)
    lang = settings.value(LANGUAGE_KEY, i18n.DEFAULT_LANGUAGE)
    return lang if lang in i18n.SUPPORTED_LANGUAGES else i18n.DEFAULT_LANGUAGE


def set_language(lang: str) -> None:
    """Сохраняет выбранный язык и сразу применяет перевод."""
    if lang not in i18n.SUPPORTED_LANGUAGES:
        lang = i18n.DEFAULT_LANGUAGE
    QSettings(i18n.SETTINGS_ORG, i18n.SETTINGS_APP).setValue(LANGUAGE_KEY, lang)
    i18n.apply_language(lang)


class SettingsPage(QWidget):
    """Страница настроек; изменения применяются и сохраняются сразу."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._radio_buttons = {}
        self.init_ui()
        self.load_settings()
        self.retranslate_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        layout.addLayout(form)

        # Настройка «Язык»: подпись слева, радио-кнопки справа в одну строку.
        radio_container = QWidget(self)
        radio_layout = QHBoxLayout(radio_container)
        radio_layout.setContentsMargins(0, 0, 0, 0)

        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        for code, label in i18n.SUPPORTED_LANGUAGES.items():
            radio = QRadioButton(label, radio_container)
            radio.toggled.connect(
                lambda checked, c=code: self._on_language_toggled(checked, c)
            )
            self.button_group.addButton(radio)
            radio_layout.addWidget(radio)
            self._radio_buttons[code] = radio

        radio_layout.addStretch(1)

        self.language_label = QLabel(self)
        form.addRow(self.language_label, radio_container)

        layout.addStretch(1)
        self.setLayout(layout)

    def load_settings(self):
        radio = self._radio_buttons.get(current_language())
        if radio is not None:
            radio.setChecked(True)

    def retranslate_ui(self):
        self.language_label.setText(self.tr("Language"))

    def _on_language_toggled(self, checked, code):
        # Реагируем только на включение радио-кнопки, не на её выключение.
        if checked and code != current_language():
            set_language(code)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
