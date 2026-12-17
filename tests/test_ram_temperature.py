from llmmon.resources.providers.ram.hwmon_resource_provider import HwmonResourceProvider


def _make_hwmon(root, dirname, driver_name, temps: dict[str, str]):
    """Создаёт фиктивный каталог hwmon с указанным именем драйвера и temp-файлами."""
    hwmon_dir = root / dirname
    hwmon_dir.mkdir(parents=True)
    (hwmon_dir / "name").write_text(f"{driver_name}\n")
    for filename, value in temps.items():
        (hwmon_dir / filename).write_text(f"{value}\n")
    return hwmon_dir


def test_get_temperature_reads_spd5118_sensor(tmp_path):
    _make_hwmon(
        tmp_path, "hwmon0", "spd5118", {"temp1_input": "45000", "temp1_label": "DIMM"}
    )
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_temperature() == 45


def test_get_temperature_reads_ee1004_sensor(tmp_path):
    _make_hwmon(tmp_path, "hwmon1", "ee1004", {"temp1_input": "52500"})
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_temperature() == 52


def test_get_temperature_skips_non_ram_drivers(tmp_path):
    _make_hwmon(
        tmp_path,
        "hwmon0",
        "coretemp",
        {"temp1_input": "49000", "temp1_label": "Package"},
    )
    _make_hwmon(
        tmp_path,
        "hwmon1",
        "nvme",
        {"temp1_input": "54850", "temp1_label": "Composite"},
    )
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_temperature() is None


def test_get_temperature_skips_non_ram_labels(tmp_path):
    _make_hwmon(
        tmp_path,
        "hwmon0",
        "spd5118",
        {"temp1_input": "45000", "temp1_label": "Sensor 1"},
    )
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_temperature() is None


def test_get_temperature_returns_none_when_no_sensor(tmp_path):
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_temperature() is None


def test_get_temperature_returns_none_when_hwmon_missing(tmp_path):
    provider = HwmonResourceProvider(hwmon_root=tmp_path / "nonexistent")
    assert provider.get_temperature() is None
    assert provider.is_available() is False


def test_memory_methods_return_none(tmp_path):
    provider = HwmonResourceProvider(hwmon_root=tmp_path)
    assert provider.get_total_memory() is None
    assert provider.get_used_memory() is None
    assert provider.get_total_swap() is None
    assert provider.get_used_swap() is None


def test_get_name(tmp_path):
    assert HwmonResourceProvider(hwmon_root=tmp_path).get_name() == "hwmon"
