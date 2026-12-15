"""Провайдер моделей llama.cpp через HTTP API llama-server в режиме router."""

import logging
import os
from typing import Any

import httpx

from llmmon.models.providers.base import BaseModelProvider, Model

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://127.0.0.1:9931"
START_TIMEOUT = 600.0
STOP_TIMEOUT = 60.0

_RUNNING_STATUSES = {"loaded", "loading", "sleeping"}
_UNAVAILABLE_STATUSES = {"downloading", "incomplete"}


class LlamaCppProvider(BaseModelProvider):
    """Источник моделей llama.cpp: /models — список, /models/load и /models/unload."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 5.0):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client: httpx.Client | None = None
        self._unavailable_logged = False
        self._single_model_mode = False

    def is_available(self) -> bool:
        try:
            response = self._get_client().get("/models")
            response.raise_for_status()
            self._mark_available()
            return True
        except httpx.HTTPError as exc:
            self._warn_unavailable("llama.cpp is unavailable: %s", exc)
            return False

    def get_name(self) -> str:
        return "llama.cpp"

    def list_installed(self) -> list[Model]:
        payload = self._get_json("/models")
        if not isinstance(payload, dict):
            return []
        models = []
        for item in payload.get("data", []):
            if not isinstance(item, dict) or item.get("id") is None:
                continue
            if self._status(item) in _UNAVAILABLE_STATUSES:
                continue
            models.append(
                Model(
                    name=str(item["id"]),
                    source=self.get_name(),
                    size=self._model_size(item),
                    can_control=not self._single_model_mode,
                )
            )
        return models

    def list_running(self) -> list[Model]:
        payload = self._get_json("/models")
        if not isinstance(payload, dict):
            return []
        models = []
        for item in payload.get("data", []):
            if not isinstance(item, dict) or item.get("id") is None:
                continue
            status = self._status(item)
            # Без статуса отвечает single-model llama-server: его модель уже загружена.
            if status is not None and status not in _RUNNING_STATUSES:
                continue
            vram, ram = self._memory(item)
            models.append(
                Model(
                    name=str(item["id"]),
                    source=self.get_name(),
                    vram=vram,
                    ram=ram,
                    can_control=not self._single_model_mode,
                )
            )
        return models

    def start(self, name: str) -> bool:
        if self._warn_single_model_mode():
            return False
        return self._post_action("/models/load", name, START_TIMEOUT, "start")

    def stop(self, name: str) -> bool:
        if self._warn_single_model_mode():
            return False
        # wait=1 ждёт завершения процесса, чтобы список обновился сразу после ответа.
        return self._post_action("/models/unload?wait=1", name, STOP_TIMEOUT, "stop")

    def _post_action(self, path: str, name: str, timeout: float, action: str) -> bool:
        try:
            with self._new_client(timeout=timeout) as client:
                response = client.post(path, json={"model": name})
                response.raise_for_status()
            self._mark_available()
            return True
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Could not %s model %s via llama.cpp: %s",
                action,
                name,
                exc.response.text.strip(),
            )
            return False
        except httpx.HTTPError as exc:
            logger.warning("Could not %s model %s via llama.cpp: %s", action, name, exc)
            return False

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(base_url=self._base_url, timeout=self._timeout)
        return self._client

    def _new_client(self, timeout: float | None = None) -> httpx.Client:
        # Свежий клиент для start/stop: методы вызываются из фонового потока,
        # а общий кэшированный клиент не потокобезопасен.
        timeout = self._timeout if timeout is None else timeout
        return httpx.Client(base_url=self._base_url, timeout=timeout)

    def _get_json(self, path: str) -> dict[str, Any] | None:
        try:
            response = self._get_client().get(path)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 503:
                self._warn_unavailable("llama.cpp is not ready yet (HTTP 503)")
            else:
                self._warn_unavailable("Error querying llama.cpp %s: %s", path, exc)
            return None
        except (httpx.HTTPError, ValueError) as exc:
            self._warn_unavailable("Error querying llama.cpp %s: %s", path, exc)
            return None
        if path == "/models" and isinstance(payload, dict):
            self._update_mode(payload)
        self._mark_available()
        return payload

    def _update_mode(self, payload: dict[str, Any]):
        data = payload.get("data")
        if not isinstance(data, list):
            return
        entries = [item for item in data if isinstance(item, dict)]
        if not entries:
            return
        self._single_model_mode = all(self._status(item) is None for item in entries)

    def _warn_single_model_mode(self) -> bool:
        if not self._single_model_mode:
            return False
        logger.warning(
            "llama.cpp is in single-model mode; use router mode to start/stop models"
        )
        return True

    def _mark_available(self):
        self._unavailable_logged = False

    def _warn_unavailable(self, message, *args):
        # Опрос идёт несколько раз в секунду: одна строка на период недоступности.
        if self._unavailable_logged:
            return
        logger.warning(message, *args)
        self._unavailable_logged = True

    @staticmethod
    def _status(item: dict[str, Any]) -> str | None:
        status = item.get("status")
        if not isinstance(status, dict):
            return None
        value = status.get("value")
        return value if isinstance(value, str) else None

    @staticmethod
    def _model_size(item: dict[str, Any]) -> int | None:
        meta = item.get("meta")
        if isinstance(meta, dict):
            size = meta.get("size")
            if isinstance(size, int):
                return size
        path = item.get("path")
        if isinstance(path, str):
            try:
                return os.path.getsize(path)
            except OSError:
                return None
        return None

    @staticmethod
    def _memory(item: dict[str, Any]) -> tuple[int | None, int | None]:
        """VRAM/RAM из memory.effective, если llama-server считает память моделей."""
        memory = item.get("memory")
        if not isinstance(memory, dict):
            return None, None
        effective = memory.get("effective")
        if not isinstance(effective, dict):
            return None, None
        devices = effective.get("devices")
        if not isinstance(devices, list):
            return None, None

        vram = 0
        ram = 0
        has_vram = False
        has_ram = False
        for device in devices:
            if not isinstance(device, dict):
                continue
            used = sum(
                value
                for key in ("model", "context", "compute")
                if isinstance(value := device.get(key), int)
            )
            if device.get("kind") == "host":
                ram += used
                has_ram = True
            else:
                vram += used
                has_vram = True
        return (vram if has_vram else None), (ram if has_ram else None)
