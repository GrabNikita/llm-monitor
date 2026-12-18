from llmmon.resources.providers.cpu import select as select_module


def _patch(monkeypatch, psutil_available, procfs_available):
    class PsutilFake:
        def is_available(self):
            return psutil_available

    class ProcfsFake:
        def is_available(self):
            return procfs_available

    monkeypatch.setattr(select_module, "PsutilResourceProvider", PsutilFake)
    monkeypatch.setattr(select_module, "ProcfsResourceProvider", ProcfsFake)
    return PsutilFake, ProcfsFake


def test_select_cpu_provider_prefers_psutil(monkeypatch):
    psutil_cls, _ = _patch(monkeypatch, psutil_available=True, procfs_available=True)
    assert isinstance(select_module.select_cpu_provider(), psutil_cls)


def test_select_cpu_provider_falls_back_to_procfs(monkeypatch):
    _, procfs_cls = _patch(monkeypatch, psutil_available=False, procfs_available=True)
    assert isinstance(select_module.select_cpu_provider(), procfs_cls)


def test_select_cpu_provider_returns_none(monkeypatch):
    _patch(monkeypatch, psutil_available=False, procfs_available=False)
    assert select_module.select_cpu_provider() is None
