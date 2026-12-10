from llmmon.resources.providers.gpu import select as select_module


def _patch(monkeypatch, pynvml_available, nvidia_available):
    class PynvmlFake:
        def is_available(self):
            return pynvml_available

    class NvidiaSMIFake:
        def is_available(self):
            return nvidia_available

    monkeypatch.setattr(select_module, "PynvmlResourceProvider", PynvmlFake)
    monkeypatch.setattr(select_module, "NvidiaSMIResourceProvider", NvidiaSMIFake)
    return PynvmlFake, NvidiaSMIFake


def test_select_gpu_provider_prefers_pynvml(monkeypatch):
    pynvml_cls, _ = _patch(monkeypatch, pynvml_available=True, nvidia_available=True)
    assert isinstance(select_module.select_gpu_provider(), pynvml_cls)


def test_select_gpu_provider_falls_back_to_nvidia_smi(monkeypatch):
    _, nvidia_cls = _patch(monkeypatch, pynvml_available=False, nvidia_available=True)
    assert isinstance(select_module.select_gpu_provider(), nvidia_cls)


def test_select_gpu_provider_returns_none(monkeypatch):
    _patch(monkeypatch, pynvml_available=False, nvidia_available=False)
    assert select_module.select_gpu_provider() is None
