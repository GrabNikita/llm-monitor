"""Локализация интерфейса: QTranslator и выбор языка в QSettings."""

import logging
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QLocale, QSettings, QTranslator
from PySide6.QtWidgets import QApplication

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"en": "English", "ru": "Русский"}
DEFAULT_LANGUAGE = "en"

SETTINGS_ORG = "llmmon"
SETTINGS_APP = "llmmon"
LANGUAGE_KEY = "language"

_translator: QTranslator | None = None

_QLOCALE_BY_LANG = {
    "en": QLocale.Language.English,
    "ru": QLocale.Language.Russian,
}


def translations_dir() -> Path:
    """Каталог с .qm-файлами, лежащий внутри пакета llmmon."""
    return Path(__file__).resolve().parent / "translations"


def current_language() -> str:
    """Возвращает выбранный язык или английский по умолчанию."""
    lang = QSettings(SETTINGS_ORG, SETTINGS_APP).value(LANGUAGE_KEY, DEFAULT_LANGUAGE)
    return lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def set_language(lang: str) -> None:
    """Переключает язык, сохраняет выбор и уведомляет виджеты о смене перевода."""
    global _translator

    if lang not in SUPPORTED_LANGUAGES:
        lang = DEFAULT_LANGUAGE

    app = QCoreApplication.instance()
    if app is not None:
        if _translator is not None:
            app.removeTranslator(_translator)
            _translator = None

        if lang != DEFAULT_LANGUAGE:
            translator = QTranslator()
            if translator.load(f"llmmon_{lang}", str(translations_dir())):
                app.installTranslator(translator)
                _translator = translator
            else:
                logger.warning(
                    "Translation for %r not found, falling back to English", lang
                )

        QLocale.setDefault(QLocale(_QLOCALE_BY_LANG[lang]))

    QSettings(SETTINGS_ORG, SETTINGS_APP).setValue(LANGUAGE_KEY, lang)
    _notify_language_change()


def _notify_language_change() -> None:
    """Рассылает QEvent.LanguageChange всем виджетам, чтобы те обновили тексты."""
    app = QCoreApplication.instance()
    if not isinstance(app, QApplication):
        return
    event = QEvent(QEvent.Type.LanguageChange)
    for widget in app.allWidgets():
        app.sendEvent(widget, event)
