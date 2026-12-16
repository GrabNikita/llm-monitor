from llmmon.resources.providers.ram import select as select_module


def _patch(monkeypatch, psutil_available, procfs_available, hwmon_available):
    class PsutilFake:
        def is_available(self):
            return psutil_available

    class ProcfsFake:
        def is_available(self):
            return procfs_available

    class HwmonFake:
        def is_available(self):
            return hwmon_available

    monkeypatch.setattr(select_module, "PsutilResourceProvider", PsutilFake)
    monkeypatch.setattr(select_module, "ProcfsResourceProvider", ProcfsFake)
    monkeypatch.setattr(select_module, "HwmonResourceProvider", HwmonFake)
    return PsutilFake, ProcfsFake, HwmonFake


def test_select_ram_provider_prefers_psutil(monkeypatch):
    psutil_cls, _, _ = _patch(
        monkeypatch,
        psutil_available=True,
        procfs_available=True,
        hwmon_available=True,
    )
    assert isinstance(select_module.select_ram_provider(), psutil_cls)


def test_select_ram_provider_falls_back_to_procfs(monkeypatch):
    _, procfs_cls, _ = _patch(
        monkeypatch,
        psutil_available=False,
        procfs_available=True,
        hwmon_available=True,
    )
    assert isinstance(select_module.select_ram_provider(), procfs_cls)


def test_select_ram_provider_falls_back_to_hwmon(monkeypatch):
    _, _, hwmon_cls = _patch(
        monkeypatch,
        psutil_available=False,
        procfs_available=False,
        hwmon_available=True,
    )
    assert isinstance(select_module.select_ram_provider(), hwmon_cls)


def test_select_ram_provider_returns_none(monkeypatch):
    _patch(
        monkeypatch,
        psutil_available=False,
        procfs_available=False,
        hwmon_available=False,
    )
    assert select_module.select_ram_provider() is None
