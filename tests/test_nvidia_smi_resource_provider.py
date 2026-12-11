import subprocess

from llmmon.resources.providers.gpu.nvidia_smi_resource_provider import (
    NvidiaSMIResourceProvider,
)


class _FakeResult:
    def __init__(self, stdout):
        self.stdout = stdout


def _make_run(which_ok=True, stdout="4096\n", fail=False):
    def run(args, **kwargs):
        if args[0] == "which":
            if which_ok:
                return _FakeResult("/usr/bin/nvidia-smi\n")
            raise subprocess.CalledProcessError(1, args)
        if fail:
            raise subprocess.CalledProcessError(1, args)
        return _FakeResult(stdout)

    return run


def test_is_available_when_binary_found(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(which_ok=True))
    assert NvidiaSMIResourceProvider().is_available() is True


def test_is_available_when_binary_missing(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(which_ok=False))
    assert NvidiaSMIResourceProvider().is_available() is False


def test_get_used_video_memory_parses_value(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(stdout="4096\n"))
    assert NvidiaSMIResourceProvider().get_used_video_memory() == 4096


def test_get_total_video_memory_parses_value(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(stdout="12288\n"))
    assert NvidiaSMIResourceProvider().get_total_video_memory() == 12288


def test_get_used_video_memory_returns_none_on_error(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(fail=True))
    assert NvidiaSMIResourceProvider().get_used_video_memory() is None


def test_get_used_video_memory_returns_none_on_bad_output(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(stdout="no digits\n"))
    assert NvidiaSMIResourceProvider().get_used_video_memory() is None


def test_get_gpu_utilization_parses_value(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(stdout="45\n"))
    assert NvidiaSMIResourceProvider().get_gpu_utilization() == 45


def test_get_temperature_parses_value(monkeypatch):
    monkeypatch.setattr(subprocess, "run", _make_run(stdout="60\n"))
    assert NvidiaSMIResourceProvider().get_temperature() == 60
