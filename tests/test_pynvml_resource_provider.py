import sys

import pytest

from llmmon.resources.providers.gpu.pynvml_resource_provider import (
    PynvmlResourceProvider,
)

_BYTES_PER_MIB = 1024 * 1024


class _NVMLError(Exception):
    pass


class _FakeMemoryInfo:
    def __init__(self, total, used):
        self.total = total
        self.used = used


class _FakeUtilization:
    def __init__(self, gpu):
        self.gpu = gpu
        self.memory = 0


class _FakePynvml:
    NVMLError = _NVMLError
    NVML_TEMPERATURE_GPU = 0

    def __init__(
        self,
        count=1,
        total=12 * _BYTES_PER_MIB,
        used=3 * _BYTES_PER_MIB,
        gpu=50,
        temperature=60,
        init_error=None,
        query_error=None,
    ):
        self.count = count
        self.total = total
        self.used = used
        self.gpu = gpu
        self.temperature = temperature
        self.init_error = init_error
        self.query_error = query_error
        self.handle = object()

    def nvmlInit(self):
        if self.init_error is not None:
            raise self.init_error

    def nvmlShutdown(self):
        pass

    def nvmlDeviceGetCount(self):
        return self.count

    def nvmlDeviceGetHandleByIndex(self, index):
        return self.handle

    def nvmlDeviceGetMemoryInfo(self, handle):
        if self.query_error is not None:
            raise self.query_error
        return _FakeMemoryInfo(self.total, self.used)

    def nvmlDeviceGetUtilizationRates(self, handle):
        if self.query_error is not None:
            raise self.query_error
        return _FakeUtilization(self.gpu)

    def nvmlDeviceGetTemperature(self, handle, sensor):
        if self.query_error is not None:
            raise self.query_error
        return self.temperature


@pytest.fixture
def fake_pynvml(monkeypatch):
    fake = _FakePynvml()
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    return fake


def test_is_available_true(fake_pynvml):
    assert PynvmlResourceProvider().is_available() is True


def test_is_available_false_on_init_error(monkeypatch):
    fake = _FakePynvml(init_error=_NVMLError("no driver"))
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    assert PynvmlResourceProvider().is_available() is False


def test_is_available_false_when_no_gpu(monkeypatch):
    fake = _FakePynvml(count=0)
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    assert PynvmlResourceProvider().is_available() is False


def test_is_available_false_when_pynvml_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "pynvml", None)
    assert PynvmlResourceProvider().is_available() is False


def test_get_used_video_memory_converts_bytes_to_mib(fake_pynvml):
    fake_pynvml.used = 3 * _BYTES_PER_MIB
    assert PynvmlResourceProvider().get_used_video_memory() == 3


def test_get_total_video_memory_converts_bytes_to_mib(fake_pynvml):
    fake_pynvml.total = 12 * _BYTES_PER_MIB
    assert PynvmlResourceProvider().get_total_video_memory() == 12


def test_get_used_video_memory_returns_none_on_error(monkeypatch):
    fake = _FakePynvml(query_error=_NVMLError("read failed"))
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    assert PynvmlResourceProvider().get_used_video_memory() is None


def test_get_gpu_utilization_returns_percent(fake_pynvml):
    fake_pynvml.gpu = 45
    assert PynvmlResourceProvider().get_gpu_utilization() == 45


def test_get_gpu_utilization_returns_none_on_error(monkeypatch):
    fake = _FakePynvml(query_error=_NVMLError("read failed"))
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    assert PynvmlResourceProvider().get_gpu_utilization() is None


def test_get_temperature_returns_celsius(fake_pynvml):
    fake_pynvml.temperature = 60
    assert PynvmlResourceProvider().get_temperature() == 60


def test_get_temperature_returns_none_on_error(monkeypatch):
    fake = _FakePynvml(query_error=_NVMLError("read failed"))
    monkeypatch.setitem(sys.modules, "pynvml", fake)
    assert PynvmlResourceProvider().get_temperature() is None
