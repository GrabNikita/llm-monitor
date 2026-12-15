import logging

import httpx
import pytest

from llmmon.models.providers.base import Model
from llmmon.models.providers.llama_cpp import LlamaCppProvider


class _FakeResponse:
    def __init__(self, payload, status_error=None):
        self._payload = payload
        self._status_error = status_error
        self.text = ""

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
    p = LlamaCppProvider()
    monkeypatch.setattr(p, "_get_client", lambda: fake)
    monkeypatch.setattr(p, "_new_client", lambda *args, **kwargs: fake)
    return p, fake


def test_is_available_true(provider):
    p, fake = provider
    fake.responses["/models"] = {"data": []}
    assert p.is_available() is True


def test_is_available_false_when_unreachable(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.is_available() is False


def test_get_name():
    assert LlamaCppProvider().get_name() == "llama.cpp"


def test_list_installed_parses_models(provider, tmp_path):
    p, fake = provider
    model_file = tmp_path / "llama3.gguf"
    model_file.write_bytes(b"gguf")
    fake.responses["/models"] = {
        "data": [
            {
                "id": "qwen3-8b",
                "status": {"value": "loaded"},
                "meta": {"size": 4_000_000_000},
            },
            {
                "id": "llama3",
                "status": {"value": "unloaded"},
                "path": str(model_file),
            },
            {"status": {"value": "unloaded"}},
        ]
    }
    assert p.list_installed() == [
        Model(name="qwen3-8b", source="llama.cpp", size=4_000_000_000),
        Model(name="llama3", source="llama.cpp", size=4),
    ]


def test_list_installed_skips_unavailable_entries(provider):
    p, fake = provider
    fake.responses["/models"] = {
        "data": [
            {"id": "partial", "status": {"value": "incomplete"}},
            {"id": "downloading", "status": {"value": "downloading"}},
            {"id": "ready", "status": {"value": "unloaded"}},
        ]
    }
    assert p.list_installed() == [
        Model(name="ready", source="llama.cpp"),
    ]


def test_list_installed_returns_empty_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.list_installed() == []


def test_list_running_selects_running_statuses(provider):
    p, fake = provider
    fake.responses["/models"] = {
        "data": [
            {"id": "loaded", "status": {"value": "loaded"}},
            {"id": "loading", "status": {"value": "loading"}},
            {"id": "sleeping", "status": {"value": "sleeping"}},
            {"id": "unloaded", "status": {"value": "unloaded"}},
            {"id": "downloading", "status": {"value": "downloading"}},
        ]
    }
    assert p.list_running() == [
        Model(name="loaded", source="llama.cpp"),
        Model(name="loading", source="llama.cpp"),
        Model(name="sleeping", source="llama.cpp"),
    ]


def test_list_running_extracts_vram_and_ram(provider):
    p, fake = provider
    fake.responses["/models"] = {
        "data": [
            {
                "id": "qwen3-8b",
                "status": {"value": "loaded"},
                "memory": {
                    "effective": {
                        "n_ctx": 8192,
                        "devices": [
                            {
                                "kind": "device",
                                "name": "CUDA0",
                                "model": 100,
                                "context": 20,
                                "compute": 5,
                            },
                            {
                                "kind": "host",
                                "name": "Host",
                                "model": 30,
                                "context": 0,
                                "compute": 1,
                            },
                        ],
                    }
                },
            }
        ]
    }
    assert p.list_running() == [
        Model(name="qwen3-8b", source="llama.cpp", vram=125, ram=31)
    ]


def test_list_running_returns_empty_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.list_running() == []


def test_router_mode_models_are_controllable(provider):
    p, fake = provider
    fake.responses["/models"] = {
        "data": [{"id": "qwen3-8b", "status": {"value": "unloaded"}}]
    }
    assert p.list_installed() == [
        Model(name="qwen3-8b", source="llama.cpp", can_control=True)
    ]


def test_single_model_server_is_listed_and_running(provider):
    p, fake = provider
    fake.responses["/models"] = {"data": [{"id": "llama3.gguf", "meta": {"size": 123}}]}
    assert p.list_installed() == [
        Model(name="llama3.gguf", source="llama.cpp", size=123, can_control=False)
    ]
    assert p.list_running() == [
        Model(name="llama3.gguf", source="llama.cpp", can_control=False)
    ]


def test_single_model_mode_does_not_control_models(provider):
    p, fake = provider
    fake.responses["/models"] = {"data": [{"id": "llama3.gguf"}]}
    p.list_installed()
    assert p.start("llama3.gguf") is False
    assert p.stop("llama3.gguf") is False
    assert fake.posted == []


def test_unavailable_warning_logged_once_until_recovery(provider, caplog):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    with caplog.at_level(logging.WARNING):
        p.list_installed()
        p.list_installed()
        assert len(caplog.records) == 1

        fake.error = None
        fake.responses["/models"] = {"data": []}
        p.list_installed()

        caplog.clear()
        fake.error = httpx.ConnectError("connection refused")
        p.list_installed()
        p.list_installed()
        assert len(caplog.records) == 1


def test_not_ready_503_has_concise_warning(provider, caplog):
    p, fake = provider
    request = httpx.Request("GET", "http://127.0.0.1:9931/models")
    response = httpx.Response(503, request=request, json={"error": "loading"})
    fake.error = httpx.HTTPStatusError(
        "503 Service Unavailable", request=request, response=response
    )
    with caplog.at_level(logging.WARNING):
        assert p.list_installed() == []
    assert "not ready yet (HTTP 503)" in caplog.text


def test_start_posts_load(provider):
    p, fake = provider
    assert p.start("qwen3-8b") is True
    assert fake.posted == [("/models/load", {"model": "qwen3-8b"})]


def test_start_returns_false_on_bad_request(provider):
    p, fake = provider
    request = httpx.Request("POST", "http://127.0.0.1:9931/models/load")
    response = httpx.Response(400, request=request, json={"error": "bad request"})
    fake.post_error = httpx.HTTPStatusError(
        "400 Bad Request", request=request, response=response
    )
    assert p.start("qwen3-8b") is False


def test_start_returns_false_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.start("qwen3-8b") is False


def test_stop_posts_unload_and_waits(provider):
    p, fake = provider
    assert p.stop("qwen3-8b") is True
    assert fake.posted == [("/models/unload?wait=1", {"model": "qwen3-8b"})]


def test_stop_returns_false_on_error(provider):
    p, fake = provider
    fake.error = httpx.ConnectError("connection refused")
    assert p.stop("qwen3-8b") is False
