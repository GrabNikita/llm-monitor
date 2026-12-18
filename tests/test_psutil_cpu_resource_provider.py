import sys
import types

import pytest

from llmmon.resources.providers.cpu.psutil_resource_provider import (
    PsutilResourceProvider,
)

_READ_ERROR = OSError("read failed")


def _temperature(label, current):
    return types.SimpleNamespace(label=label, current=current)


def _fake_psutil(utilization=12.6, error=None, sensors=None, sensors_error=None):
    fake = types.ModuleType("psutil")

    def cpu_percent(interval=None):
        if error is not None:
            raise error
        return utilization

    def sensors_temperatures():
        if sensors_error is not None:
            raise sensors_error
        return sensors or {}

    fake.cpu_percent = cpu_percent
    fake.sensors_temperatures = sensors_temperatures
    return fake


@pytest.fixture
def fake_psutil(monkeypatch):
    fake = _fake_psutil(
        sensors={
            "coretemp": [
                _temperature("Core 0", 40.0),
                _temperature("Package id 0", 55.0),
            ],
            "nvme": [_temperature("Composite", 70.0)],
        }
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return fake


def test_is_available_true(fake_psutil):
    assert PsutilResourceProvider().is_available() is True


def test_is_available_false_when_psutil_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    assert PsutilResourceProvider().is_available() is False


def test_is_available_false_on_read_error(monkeypatch):
    fake = _fake_psutil(error=_READ_ERROR)
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().is_available() is False


def test_get_cpu_utilization_rounds_to_int(fake_psutil):
    assert PsutilResourceProvider().get_cpu_utilization() == 13


def test_get_cpu_utilization_returns_none_on_error(monkeypatch):
    fake = _fake_psutil(error=_READ_ERROR)
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_cpu_utilization() is None


def test_get_cpu_utilization_returns_none_when_psutil_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    assert PsutilResourceProvider().get_cpu_utilization() is None


def test_get_temperature_prefers_package_label(fake_psutil):
    assert PsutilResourceProvider().get_temperature() == 55


def test_get_temperature_falls_back_to_first_entry(monkeypatch):
    fake = _fake_psutil(
        sensors={"k10temp": [_temperature("Tccd1", 47.2), _temperature("Tccd2", 50.0)]}
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_temperature() == 47


def test_get_temperature_ignores_non_cpu_chips(monkeypatch):
    fake = _fake_psutil(
        sensors={"nvme": [_temperature("Composite", 70.0)]},
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_temperature() is None


def test_get_temperature_returns_none_on_error(monkeypatch):
    fake = _fake_psutil(sensors_error=_READ_ERROR)
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_temperature() is None


def test_get_temperature_returns_none_when_sensors_api_missing(monkeypatch):
    fake = types.ModuleType("psutil")
    fake.cpu_percent = lambda interval=None: 0.0
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_temperature() is None


def test_get_name(fake_psutil):
    assert PsutilResourceProvider().get_name() == "psutil"
