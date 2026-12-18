import json

from llmmon.models.providers.base import Model
from llmmon.status_exporter import collect_status, write_status


class _FakeGpu:
    def get_name(self):
        return "Fake"

    def get_gpu_utilization(self):
        return 42

    def get_used_video_memory(self):
        return 1000

    def get_total_video_memory(self):
        return 8000


class _FakeRam:
    def get_name(self):
        return "psutil"

    def get_used_memory(self):
        return 16384

    def get_total_memory(self):
        return 32768

    def get_used_swap(self):
        return 1024

    def get_total_swap(self):
        return 8192


class _FakeCpu:
    def get_name(self):
        return "psutil"

    def get_cpu_utilization(self):
        return 23

    def get_temperature(self):
        return 55


class _FakeModels:
    def __init__(self, models):
        self._models = models

    def list_running(self):
        return self._models


def test_collect_status_with_gpu_and_models():
    gpu = _FakeGpu()
    models = _FakeModels(
        [
            Model(name="a", source="Ollama"),
            Model(name="b", source="Ollama"),
        ]
    )
    result = collect_status(gpu, models)
    assert result["gpu"]["utilization"] == 42
    assert result["gpu"]["used_video_memory"] == 1000
    assert result["gpu"]["total_video_memory"] == 8000
    assert result["models"]["running"] == 2
    assert result["models"]["names"] == ["a", "b"]


def test_collect_status_includes_display():
    result = collect_status(
        _FakeGpu(),
        _FakeModels(
            [Model(name="a", source="Ollama"), Model(name="b", source="Ollama")]
        ),
    )
    assert result["display"] == "GPU 42% · 1.0/8 GB · 2 model(s)"


def test_collect_status_without_gpu():
    models = _FakeModels([])
    result = collect_status(None, models)
    assert result["gpu"]["utilization"] is None
    assert result["gpu"]["used_video_memory"] is None
    assert result["models"]["running"] == 0


def test_collect_status_includes_ram():
    result = collect_status(_FakeGpu(), _FakeModels([]), _FakeRam())
    assert result["ram"] == {
        "name": "psutil",
        "used_memory": 16384,
        "total_memory": 32768,
        "used_swap": 1024,
        "total_swap": 8192,
    }
    assert result["ram_display"] == "RAM 16.0/32 GB · 1.0/8 GB"


def test_collect_status_without_ram_provider():
    result = collect_status(_FakeGpu(), _FakeModels([]))
    assert result["ram"]["used_memory"] is None
    assert result["ram_display"] == "RAM — · —"


def test_collect_status_with_broken_ram_provider():
    class _BrokenRam:
        def get_name(self):
            return "broken"

        def get_used_memory(self):
            raise RuntimeError("boom")

    result = collect_status(_FakeGpu(), _FakeModels([]), _BrokenRam())
    assert result["ram"]["used_memory"] is None
    assert result["ram_display"] == "RAM — · —"


def test_collect_status_includes_cpu():
    result = collect_status(_FakeGpu(), _FakeModels([]), _FakeRam(), _FakeCpu())
    assert result["cpu"] == {
        "name": "psutil",
        "utilization": 23,
        "temperature": 55,
    }
    assert result["cpu_display"] == "CPU 23% · 55 °C"


def test_collect_status_without_cpu_provider():
    result = collect_status(_FakeGpu(), _FakeModels([]))
    assert result["cpu"]["utilization"] is None
    assert result["cpu_display"] == "CPU — · —"


def test_collect_status_with_broken_cpu_provider():
    class _BrokenCpu:
        def get_name(self):
            return "broken"

        def get_cpu_utilization(self):
            raise RuntimeError("boom")

    result = collect_status(_FakeGpu(), _FakeModels([]), None, _BrokenCpu())
    assert result["cpu"]["utilization"] is None
    assert result["cpu_display"] == "CPU — · —"


def test_write_status_writes_json(tmp_path):
    path = tmp_path / "status.json"
    write_status({"gpu": {"utilization": 1}}, path)
    assert json.loads(path.read_text(encoding="utf-8")) == {"gpu": {"utilization": 1}}
