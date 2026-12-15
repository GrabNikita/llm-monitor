import sys
import types

import pytest

from llmmon.resources.providers.ram.psutil_resource_provider import (
    PsutilResourceProvider,
)

_MIB = 1024 * 1024


class _FakeOSError(OSError):
    pass


def _fake_psutil(total, used, error=None):
    fake = types.ModuleType("psutil")

    def virtual_memory():
        if error is not None:
            raise error
        return types.SimpleNamespace(total=total, used=used)

    fake.virtual_memory = virtual_memory
    return fake


@pytest.fixture
def fake_psutil(monkeypatch):
    # 16 ГиБ всего, 3 ГиБ занято (в байтах, как отдаёт psutil)
    fake = _fake_psutil(total=16 * 1024 * _MIB, used=3 * 1024 * _MIB)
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


def test_get_name(fake_psutil):
    assert PsutilResourceProvider().get_name() == "psutil"
