"""Тесты хранения и применения языка (настройки)."""

from PySide6.QtCore import QSettings

from llmmon.settings import settings_page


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
    assert settings_page.current_language() == "en"


def test_language_roundtrip(tmp_path):
    _isolate_settings(tmp_path)
    settings_page.set_language("ru")
    assert settings_page.current_language() == "ru"


def test_unknown_language_falls_back_to_english(tmp_path):
    _isolate_settings(tmp_path)
    settings_page.set_language("de")
    assert settings_page.current_language() == "en"
