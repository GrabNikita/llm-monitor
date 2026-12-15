from llmmon.models.providers.base import Model
from llmmon.models.providers.registry import ModelProviderRegistry


class _FakeProvider:
    def __init__(self, name, installed=None, running=None):
        self._name = name
        self._installed = installed or []
        self._running = running or []
        self.started = []
        self.stopped = []

    def is_available(self):
        return True

    def get_name(self):
        return self._name

    def list_installed(self):
        return self._installed

    def list_running(self):
        return self._running

    def start(self, name):
        self.started.append(name)
        return True

    def stop(self, name):
        self.stopped.append(name)
        return True


class _FailingProvider(_FakeProvider):
    def list_installed(self):
        raise RuntimeError("boom")

    def list_running(self):
        raise RuntimeError("boom")


def test_registry_aggregates_models_from_all_providers():
    ollama = _FakeProvider(
        "Ollama",
        installed=[Model(name="a", source="Ollama")],
        running=[Model(name="a", source="Ollama", vram=10)],
    )
    llama = _FakeProvider(
        "llama.cpp",
        installed=[Model(name="b", source="llama.cpp")],
        running=[Model(name="b", source="llama.cpp", ram=20)],
    )
    registry = ModelProviderRegistry([ollama, llama])
    assert registry.list_installed() == [
        Model(name="a", source="Ollama"),
        Model(name="b", source="llama.cpp"),
    ]
    assert registry.list_running() == [
        Model(name="a", source="Ollama", vram=10),
        Model(name="b", source="llama.cpp", ram=20),
    ]


def test_registry_routes_start_and_stop_by_source():
    ollama = _FakeProvider("Ollama")
    llama = _FakeProvider("llama.cpp")
    registry = ModelProviderRegistry([ollama, llama])
    assert registry.start("llama.cpp", "qwen3-8b") is True
    assert registry.stop("Ollama", "llama3:8b") is True
    assert ollama.started == []
    assert ollama.stopped == ["llama3:8b"]
    assert llama.started == ["qwen3-8b"]
    assert llama.stopped == []


def test_registry_returns_false_for_unknown_source():
    registry = ModelProviderRegistry([_FakeProvider("Ollama")])
    assert registry.start("unknown", "model") is False
    assert registry.stop("unknown", "model") is False


def test_registry_isolates_failing_provider():
    registry = ModelProviderRegistry(
        [
            _FailingProvider("Broken"),
            _FakeProvider("llama.cpp", running=[Model(name="b", source="llama.cpp")]),
        ]
    )
    assert registry.list_installed() == []
    assert registry.list_running() == [Model(name="b", source="llama.cpp")]


def test_registry_default_providers():
    registry = ModelProviderRegistry()
    assert [provider.get_name() for provider in registry.providers] == [
        "Ollama",
        "llama.cpp",
    ]
