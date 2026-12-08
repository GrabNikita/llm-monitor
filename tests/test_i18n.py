"""Тесты модуля локализации (выбор языка и хранение в QSettings)."""

from PySide6.QtCore import QSettings

from llmmon import i18n


def _isolate_settings(tmp_path):
    """Перенаправляет QSettings пользователя во временный каталог."""
    QSettings.setPath(
        QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path)
    )
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path)
    )


def test_default_language_is_english(tmp_path):
    _isolate_settings(tmp_path)
    assert i18n.current_language() == "en"


def test_language_roundtrip(tmp_path):
    _isolate_settings(tmp_path)
    i18n.set_language("ru")
    assert i18n.current_language() == "ru"


def test_unknown_language_falls_back_to_english(tmp_path):
    _isolate_settings(tmp_path)
    i18n.set_language("de")
    assert i18n.current_language() == "en"
