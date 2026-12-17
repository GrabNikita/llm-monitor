from llmmon.resources.providers.ram.procfs_resource_provider import (
    ProcfsResourceProvider,
)

_SAMPLE_MEMINFO = """MemTotal:       15671708 kB
MemFree:         194588 kB
MemAvailable:   12601096 kB
Buffers:           3732 kB
Cached:        12580860 kB
SwapCached:            0 kB
SwapTotal:      4194300 kB
SwapFree:       3145724 kB
HugePages_Total:       0
Hugepagesize:       2048 kB
"""


def _write_meminfo(tmp_path, text):
    path = tmp_path / "meminfo"
    path.write_text(text)
    return ProcfsResourceProvider(meminfo_path=path)


def test_get_total_memory_converts_kib_to_mib(tmp_path):
    provider = _write_meminfo(tmp_path, _SAMPLE_MEMINFO)
    assert provider.get_total_memory() == 15671708 // 1024


def test_get_used_memory_is_total_minus_available(tmp_path):
    provider = _write_meminfo(tmp_path, _SAMPLE_MEMINFO)
    expected = (15671708 - 12601096) // 1024
    assert provider.get_used_memory() == expected


def test_is_available_true(tmp_path):
    assert _write_meminfo(tmp_path, _SAMPLE_MEMINFO).is_available() is True


def test_returns_none_when_meminfo_missing(tmp_path):
    provider = ProcfsResourceProvider(meminfo_path=tmp_path / "nonexistent")
    assert provider.is_available() is False
    assert provider.get_total_memory() is None
    assert provider.get_used_memory() is None


def test_get_used_memory_requires_mem_available(tmp_path):
    provider = _write_meminfo(
        tmp_path, "MemTotal:       15671708 kB\nMemFree:  194588 kB\n"
    )
    assert provider.get_total_memory() == 15671708 // 1024
    assert provider.get_used_memory() is None


def test_ignores_malformed_lines(tmp_path):
    text = "MemTotal:       15671708 kB\nbroken line without colon\nMemAvailable: not_a_number kB\n"
    provider = _write_meminfo(tmp_path, text)
    assert provider.get_total_memory() == 15671708 // 1024
    assert provider.get_used_memory() is None


def test_get_total_swap_converts_kib_to_mib(tmp_path):
    provider = _write_meminfo(tmp_path, _SAMPLE_MEMINFO)
    assert provider.get_total_swap() == 4194300 // 1024


def test_get_used_swap_is_total_minus_free(tmp_path):
    provider = _write_meminfo(tmp_path, _SAMPLE_MEMINFO)
    assert provider.get_used_swap() == (4194300 - 3145724) // 1024


def test_swap_returns_none_without_swap_keys(tmp_path):
    provider = _write_meminfo(tmp_path, "MemTotal:       15671708 kB\n")
    assert provider.get_total_swap() is None
    assert provider.get_used_swap() is None


def test_temperature_is_none(tmp_path):
    assert _write_meminfo(tmp_path, _SAMPLE_MEMINFO).get_temperature() is None


def test_get_name(tmp_path):
    assert _write_meminfo(tmp_path, _SAMPLE_MEMINFO).get_name() == "/proc/meminfo"
