import logging
import subprocess

import httpx
import pytest

from llmmon.models.providers.base import Model
from llmmon.models.providers.ollama import OllamaProvider


class _FakeResponse:
    def __init__(self, payload, status_error=None):
        self._payload = payload
        self._status_error = status_error

    def raise_for_status(self):
        if self._status_error is not None:
            raise self._status_error

    def json(self):
        return self._payload


class _FakeClient:
    def __init__(self):
        self.responses = {}
        self.error = None
        self.posted = []
        self.post_error = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def get(self, path):
        if self.error is not None:
            raise self.error
        return _FakeResponse(self.responses.get(path))

    def post(self, path, json=None):
        self.posted.append((path, json))
        if self.error is not None:
            raise self.error
        return _FakeResponse(self.responses.get(path), status_error=self.post_error)


@pytest.fixture
def provider(monkeypatch):
    fake = _FakeClient()
    p = OllamaProvider()
    monkeypatch.setattr(p, "_get_client", lambda: fake)
    monkeypatch.setattr(p, "_new_client", lambda: fake)
    return p, fake


def test_is_available_true(provider):
    p, fake = provider
    fake.responses["/api/tags"] = {"models": []}
    assert p.is_available() is True


def test_is_available_false_when_unreachable(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.is_available() is False


def test_get_name():
    assert OllamaProvider().get_name() == "Ollama"


def test_list_installed_parses_tags(provider):
    p, fake = provider
    fake.responses["/api/tags"] = {
        "models": [
            {"name": "llama3:8b", "size": 4_661_232_701},
            {"name": "mistral", "size": 4_100_000_000},
        ]
    }
    assert p.list_installed() == [
        Model(name="llama3:8b", source="Ollama", size=4_661_232_701),
        Model(name="mistral", source="Ollama", size=4_100_000_000),
    ]


def test_list_installed_skips_entries_without_name(provider):
    p, fake = provider
    fake.responses["/api/tags"] = {"models": [{"size": 123}]}
    assert p.list_installed() == []


def test_list_installed_returns_empty_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.list_installed() == []


def test_list_running_parses_ps_and_computes_ram(provider):
    p, fake = provider
    fake.responses["/api/ps"] = {
        "models": [
            {"name": "llama3:8b", "size": 5_000_000_000, "size_vram": 3_000_000_000}
        ]
    }
    assert p.list_running() == [
        Model(name="llama3:8b", source="Ollama", vram=3_000_000_000, ram=2_000_000_000)
    ]


def test_list_running_returns_empty_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.list_running() == []


def test_unavailable_warning_logged_once_until_recovery(provider, caplog):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    with caplog.at_level(logging.WARNING):
        p.list_installed()
        p.list_installed()
        assert len(caplog.records) == 1

        fake.error = None
        fake.responses["/api/tags"] = {"models": []}
        p.list_installed()

        caplog.clear()
        fake.error = httpx.ConnectError("connection refused")
        p.list_installed()
        p.list_installed()
        assert len(caplog.records) == 1


def test_start_posts_generate(provider):
    p, fake = provider
    assert p.start("llama3:8b") is True
    assert fake.posted == [
        (
            "/api/generate",
            {"model": "llama3:8b", "stream": False},
        )
    ]


def test_start_returns_false_on_bad_request(provider):
    p, fake = provider
    request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
    response = httpx.Response(400, request=request, json={"error": "bad request"})
    fake.post_error = httpx.HTTPStatusError(
        "400 Bad Request", request=request, response=response
    )
    assert p.start("llama3:8b") is False


def test_start_returns_false_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.start("llama3:8b") is False


def test_stop_runs_ollama_stop_subprocess(provider, monkeypatch):
    p, _ = provider
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert p.stop("llama3:8b") is True
    assert calls == [["ollama", "stop", "llama3:8b"]]


def test_stop_returns_false_on_error(provider, monkeypatch):
    p, _ = provider

    def fake_run(args, **kwargs):
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert p.stop("llama3:8b") is False
