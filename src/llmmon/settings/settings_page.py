from PySide6.QtCore import QEvent, QSettings, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QRadioButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from llmmon import i18n
from llmmon.settings.gpu_settings import GpuSettingWidget

LANGUAGE_KEY = "language"

SECTION_WIDTH = 180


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
    """Страница настроек: слева список разделов, справа их контент.

    Изменения применяются и сохраняются сразу.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._radio_buttons = {}
        self.init_ui()
        self.load_settings()
        self.retranslate_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)

        # Левая колонка: список разделов настроек.
        self._section_list = QListWidget(self)
        self._section_list.setFixedWidth(SECTION_WIDTH)
        layout.addWidget(self._section_list)

        # Правая часть: контент выбранного раздела; строка списка соответствует
        # странице стека.
        self._stack = QStackedWidget(self)
        layout.addWidget(self._stack, 1)
        self._section_list.currentRowChanged.connect(self._stack.setCurrentIndex)

        # Язык открывается по умолчанию (первая строка списка).
        self._add_section("Language", self._build_language_page())
        self.gpu_widget = GpuSettingWidget(self)
        self._add_section("GPU", self.gpu_widget)
        # addItem сам по себе не делает строку текущей и не подсвечивает её.
        self._section_list.setCurrentRow(0)

    def _add_section(self, title: str, page: QWidget):
        item = QListWidgetItem(title, self._section_list)
        # Исходный заголовок храним для retranslate_ui при смене языка.
        item.setData(Qt.ItemDataRole.UserRole, title)
        self._stack.addWidget(page)

    def _build_language_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)

        form = QFormLayout()
        layout.addLayout(form)

        # Настройка «Язык»: подпись слева, радио-кнопки справа в одну строку.
        radio_container = QWidget(page)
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

        self.language_label = QLabel(page)
        form.addRow(self.language_label, radio_container)

        layout.addStretch(1)
        return page

    def load_settings(self):
        radio = self._radio_buttons.get(current_language())
        if radio is not None:
            radio.setChecked(True)

    def retranslate_ui(self):
        self.language_label.setText(self.tr("Language"))
        for i in range(self._section_list.count()):
            item = self._section_list.item(i)
            item.setText(self.tr(item.data(Qt.ItemDataRole.UserRole)))

    def _on_language_toggled(self, checked, code):
        # Реагируем только на включение радио-кнопки, не на её выключение.
        if checked and code != current_language():
            set_language(code)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)
