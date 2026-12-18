from llmmon.resources.providers.cpu.procfs_resource_provider import (
    ProcfsResourceProvider,
)

_FIRST_STAT = """cpu  100 0 100 800 0 0 0 0 0 0
cpu0 50 0 50 400 0 0 0 0 0 0
"""

_SECOND_STAT = """cpu  150 0 150 900 0 0 0 0 0 0
cpu0 75 0 75 450 0 0 0 0 0 0
"""


def _write_stat(tmp_path, text):
    path = tmp_path / "stat"
    path.write_text(text)
    return ProcfsResourceProvider(stat_path=path), path


def test_is_available_true(tmp_path):
    provider, _ = _write_stat(tmp_path, _FIRST_STAT)
    assert provider.is_available() is True


def test_is_available_false_when_stat_missing(tmp_path):
    provider = ProcfsResourceProvider(stat_path=tmp_path / "nonexistent")
    assert provider.is_available() is False


def test_first_call_returns_none_then_computes_delta(tmp_path):
    provider, path = _write_stat(tmp_path, _FIRST_STAT)
    assert provider.get_cpu_utilization() is None
    path.write_text(_SECOND_STAT)
    assert provider.get_cpu_utilization() == 50


def test_utilization_returns_none_when_no_cpu_line(tmp_path):
    provider, _ = _write_stat(tmp_path, "cpu0 1 2 3 4 5 6 7 8\n")
    assert provider.get_cpu_utilization() is None


def test_utilization_returns_none_when_fields_missing(tmp_path):
    provider, _ = _write_stat(tmp_path, "cpu 1 2 3\n")
    assert provider.get_cpu_utilization() is None


def test_utilization_returns_none_when_line_malformed(tmp_path):
    provider, _ = _write_stat(tmp_path, "cpu a b c d e f g h\n")
    assert provider.get_cpu_utilization() is None


def test_utilization_returns_none_when_total_does_not_grow(tmp_path):
    provider, path = _write_stat(tmp_path, _FIRST_STAT)
    assert provider.get_cpu_utilization() is None
    path.write_text(_FIRST_STAT)
    assert provider.get_cpu_utilization() is None


def test_get_temperature_is_none(tmp_path):
    provider, _ = _write_stat(tmp_path, _FIRST_STAT)
    assert provider.get_temperature() is None


def test_get_name(tmp_path):
    provider, _ = _write_stat(tmp_path, _FIRST_STAT)
    assert provider.get_name() == "/proc/stat"
