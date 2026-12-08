"""Локализация интерфейса: применение QTranslator."""

import logging
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QLocale, QTranslator
from PySide6.QtWidgets import QApplication

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"en": "English", "ru": "Русский"}
DEFAULT_LANGUAGE = "en"

SETTINGS_ORG = "llmmon"
SETTINGS_APP = "llmmon"

_translator: QTranslator | None = None

_QLOCALE_BY_LANG = {
    "en": QLocale.Language.English,
    "ru": QLocale.Language.Russian,
}


def translations_dir() -> Path:
    """Каталог с .qm-файлами, лежащий внутри пакета llmmon."""
    return Path(__file__).resolve().parent / "translations"


def apply_language(lang: str) -> None:
    """Применяет перевод для указанного языка (не сохраняет выбор)."""
    global _translator

    app = QCoreApplication.instance()
    if app is not None:
        if _translator is not None:
            app.removeTranslator(_translator)
            _translator = None

        # Английский — базовый язык (строки в коде), .qm нужен только для остальных.
        if lang != DEFAULT_LANGUAGE:
            translator = QTranslator()
            if translator.load(f"llmmon_{lang}", str(translations_dir())):
                app.installTranslator(translator)
                _translator = translator
            else:
                logger.warning(
                    "Translation for %r not found, falling back to English", lang
                )

        locale = _QLOCALE_BY_LANG.get(lang, QLocale.Language.English)
        QLocale.setDefault(QLocale(locale))

    _notify_language_change()


def _notify_language_change() -> None:
    """Рассылает QEvent.LanguageChange всем виджетам, чтобы те обновили тексты."""
    app = QCoreApplication.instance()
    if not isinstance(app, QApplication):
        return
    event = QEvent(QEvent.Type.LanguageChange)
    for widget in app.allWidgets():
        app.sendEvent(widget, event)
