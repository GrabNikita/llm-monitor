"""Тесты хранения настроек ресурсов GPU."""

from PySide6.QtCore import QSettings

from llmmon.resources.providers.gpu import select as select_module
from llmmon.settings import gpu_settings


def _isolate_settings(tmp_path):
    """Перенаправляет QSettings пользователя во временный каталог."""
    QSettings.setPath(
        QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path)
    )
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path)
    )


def test_default_show_gpu_in_window(tmp_path):
    _isolate_settings(tmp_path)
    assert gpu_settings.show_gpu_in_window() is True


def test_show_gpu_roundtrip(tmp_path):
    _isolate_settings(tmp_path)
    gpu_settings.set_show_gpu_in_window(False)
    assert gpu_settings.show_gpu_in_window() is False
    gpu_settings.set_show_gpu_in_window(True)
    assert gpu_settings.show_gpu_in_window() is True


def test_gpu_metrics_default_to_visible(tmp_path):
    _isolate_settings(tmp_path)
    assert gpu_settings.show_gpu_utilization_in_window() is True
    assert gpu_settings.show_gpu_temperature_in_window() is True
    assert gpu_settings.show_gpu_used_video_memory_in_window() is True
    assert gpu_settings.show_gpu_total_video_memory_in_window() is True


def test_gpu_metrics_roundtrip(tmp_path):
    _isolate_settings(tmp_path)
    gpu_settings.set_show_gpu_utilization_in_window(False)
    gpu_settings.set_show_gpu_temperature_in_window(False)
    gpu_settings.set_show_gpu_used_video_memory_in_window(False)
    gpu_settings.set_show_gpu_total_video_memory_in_window(False)
    assert gpu_settings.show_gpu_utilization_in_window() is False
    assert gpu_settings.show_gpu_temperature_in_window() is False
    assert gpu_settings.show_gpu_used_video_memory_in_window() is False
    assert gpu_settings.show_gpu_total_video_memory_in_window() is False


def test_default_preferred_provider_is_empty(tmp_path):
    _isolate_settings(tmp_path)
    assert gpu_settings.preferred_gpu_provider() == ""


def test_preferred_provider_roundtrip(tmp_path):
    _isolate_settings(tmp_path)
    gpu_settings.set_preferred_gpu_provider("nvidia-smi")
    assert gpu_settings.preferred_gpu_provider() == "nvidia-smi"


def test_gpu_settings_emits_changed_on_metric_change(tmp_path):
    _isolate_settings(tmp_path)
    settings = gpu_settings.GpuSettings()
    changes = []
    settings.changed.connect(lambda: changes.append(True))
    settings.set_show_gpu_utilization_in_window(False)
    assert changes == [True]


def test_gpu_settings_available_providers(monkeypatch):
    class _Provider:
        def __init__(self, name):
            self._name = name

        def get_name(self):
            return self._name

    monkeypatch.setattr(
        select_module,
        "available_gpu_providers",
        lambda: [_Provider("NVML (pynvml)"), _Provider("nvidia-smi")],
    )
    assert gpu_settings.GpuSettings().available_providers() == [
        "NVML (pynvml)",
        "nvidia-smi",
    ]
