import sys
import types

import pytest

from llmmon.resources.providers.ram.psutil_resource_provider import (
    PsutilResourceProvider,
)

_MIB = 1024 * 1024


class _FakeOSError(OSError):
    pass


def _fake_psutil(
    total,
    used,
    error=None,
    swap_total=0,
    swap_used=0,
    swap_error=None,
):
    fake = types.ModuleType("psutil")

    def virtual_memory():
        if error is not None:
            raise error
        return types.SimpleNamespace(total=total, used=used)

    def swap_memory():
        if swap_error is not None:
            raise swap_error
        return types.SimpleNamespace(total=swap_total, used=swap_used)

    fake.virtual_memory = virtual_memory
    fake.swap_memory = swap_memory
    return fake


@pytest.fixture
def fake_psutil(monkeypatch):
    # 16 ГиБ ОЗУ (3 занято), 4 ГиБ своп (1 занят) — в байтах, как отдаёт psutil
    fake = _fake_psutil(
        total=16 * 1024 * _MIB,
        used=3 * 1024 * _MIB,
        swap_total=4 * 1024 * _MIB,
        swap_used=1 * 1024 * _MIB,
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return fake


def test_is_available_true(fake_psutil):
    assert PsutilResourceProvider().is_available() is True


def test_is_available_false_when_psutil_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    assert PsutilResourceProvider().is_available() is False


def test_get_total_memory_converts_bytes_to_mib(fake_psutil):
    assert PsutilResourceProvider().get_total_memory() == 16 * 1024


def test_get_used_memory_converts_bytes_to_mib(fake_psutil):
    assert PsutilResourceProvider().get_used_memory() == 3 * 1024


def test_get_used_memory_returns_none_on_error(monkeypatch):
    fake = _fake_psutil(total=0, used=0, error=_FakeOSError("read failed"))
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert PsutilResourceProvider().get_used_memory() is None


def test_get_total_memory_returns_none_when_psutil_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    assert PsutilResourceProvider().get_total_memory() is None


def test_temperature_is_none(fake_psutil):
    assert PsutilResourceProvider().get_temperature() is None


def test_get_total_swap_converts_bytes_to_mib(fake_psutil):
    assert PsutilResourceProvider().get_total_swap() == 4 * 1024


def test_get_used_swap_converts_bytes_to_mib(fake_psutil):
    assert PsutilResourceProvider().get_used_swap() == 1 * 1024


def test_get_swap_returns_none_on_error(monkeypatch):
    fake = _fake_psutil(
        total=0,
        used=0,
        swap_total=0,
        swap_used=0,
        swap_error=_FakeOSError("read failed"),
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    provider = PsutilResourceProvider()
    assert provider.get_total_swap() is None
    assert provider.get_used_swap() is None


def test_get_swap_returns_none_when_psutil_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    provider = PsutilResourceProvider()
    assert provider.get_total_swap() is None
    assert provider.get_used_swap() is None


def test_get_name(fake_psutil):
    assert PsutilResourceProvider().get_name() == "psutil"
