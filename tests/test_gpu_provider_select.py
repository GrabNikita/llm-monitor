"""Тесты выбора провайдера GPU с учётом настроек пользователя."""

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


def _patch(monkeypatch, pynvml_available, nvidia_available):
    class PynvmlFake:
        def is_available(self):
            return pynvml_available

        def get_name(self):
            return "NVML (pynvml)"

    class NvidiaSMIFake:
        def is_available(self):
            return nvidia_available

        def get_name(self):
            return "nvidia-smi"

    monkeypatch.setattr(select_module, "PynvmlResourceProvider", PynvmlFake)
    monkeypatch.setattr(select_module, "NvidiaSMIResourceProvider", NvidiaSMIFake)
    return PynvmlFake, NvidiaSMIFake


def test_select_gpu_provider_prefers_pynvml(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    pynvml_cls, _ = _patch(monkeypatch, pynvml_available=True, nvidia_available=True)
    assert isinstance(select_module.select_gpu_provider(), pynvml_cls)


def test_select_gpu_provider_falls_back_to_nvidia_smi(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    _, nvidia_cls = _patch(monkeypatch, pynvml_available=False, nvidia_available=True)
    assert isinstance(select_module.select_gpu_provider(), nvidia_cls)


def test_select_gpu_provider_returns_none(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    _patch(monkeypatch, pynvml_available=False, nvidia_available=False)
    assert select_module.select_gpu_provider() is None


def test_preferred_provider_is_honored(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    _patch(monkeypatch, pynvml_available=True, nvidia_available=True)
    gpu_settings.set_preferred_gpu_provider("nvidia-smi")
    assert select_module.select_gpu_provider().get_name() == "nvidia-smi"


def test_preferred_provider_matching_pynvml(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    _patch(monkeypatch, pynvml_available=True, nvidia_available=True)
    gpu_settings.set_preferred_gpu_provider("NVML (pynvml)")
    assert select_module.select_gpu_provider().get_name() == "NVML (pynvml)"


def test_unavailable_preferred_provider_falls_back_to_auto(tmp_path, monkeypatch):
    _isolate_settings(tmp_path)
    _patch(monkeypatch, pynvml_available=True, nvidia_available=True)
    gpu_settings.set_preferred_gpu_provider("missing")
    assert select_module.select_gpu_provider().get_name() == "NVML (pynvml)"


def test_preferred_provider_unavailable_falls_back_to_available(tmp_path, monkeypatch):
    # Предпочтительный NVML недоступен — должен выбраться nvidia-smi.
    _isolate_settings(tmp_path)
    _patch(monkeypatch, pynvml_available=False, nvidia_available=True)
    gpu_settings.set_preferred_gpu_provider("NVML (pynvml)")
    assert select_module.select_gpu_provider().get_name() == "nvidia-smi"
