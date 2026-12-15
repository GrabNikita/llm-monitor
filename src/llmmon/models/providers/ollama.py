"""Провайдер моделей Ollama через HTTP API демона (http://127.0.0.1:11434)."""

import logging
import subprocess
from typing import Any

import httpx

from llmmon.models.providers.base import BaseModelProvider, Model

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://127.0.0.1:11434"


class OllamaProvider(BaseModelProvider):
    """Источник моделей Ollama: /api/tags — установленные, /api/ps — запущенные."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 5.0):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client: httpx.Client | None = None
        self._unavailable_logged = False

    def is_available(self) -> bool:
        try:
            response = self._get_client().get("/api/tags")
            response.raise_for_status()
            self._mark_available()
            return True
        except httpx.HTTPError as exc:
            self._warn_unavailable("Ollama is unavailable: %s", exc)
            return False

    def get_name(self) -> str:
        return "Ollama"

    def list_installed(self) -> list[Model]:
        payload = self._get_json("/api/tags")
        if payload is None:
            return []
        models = []
        for item in payload.get("models", []):
            name = item.get("name")
            if not name:
                continue
            models.append(
                Model(name=name, source=self.get_name(), size=item.get("size"))
            )
        return models

    def list_running(self) -> list[Model]:
        payload = self._get_json("/api/ps")
        if payload is None:
            return []
        models = []
        for item in payload.get("models", []):
            name = item.get("name")
            if not name:
                continue
            vram = item.get("size_vram")
            models.append(
                Model(
                    name=name,
                    source=self.get_name(),
                    vram=vram,
                    ram=self._compute_ram(item.get("size"), vram),
                )
            )
        return models

    def start(self, name: str) -> bool:
        # Загрузка модели — запрос без prompt: пустая строка даёт 400 в Ollama 0.40.
        # keep_alive не задаём — действует настройка Ollama по умолчанию (5 минут).
        try:
            with self._new_client() as client:
                response = client.post(
                    "/api/generate",
                    json={"model": name, "stream": False},
                )
                response.raise_for_status()
            self._mark_available()
            return True
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Could not start model %s via Ollama: %s",
                name,
                exc.response.text.strip(),
            )
            return False
        except httpx.HTTPError as exc:
            logger.warning("Could not start model %s via Ollama: %s", name, exc)
            return False

    def stop(self, name: str) -> bool:
        try:
            subprocess.run(
                ["ollama", "stop", name],
                capture_output=True,
                text=True,
                check=True,
            )
            return True
        except (subprocess.CalledProcessError, OSError) as exc:
            logger.warning("Could not stop model %s: %s", name, exc)
            return False

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(base_url=self._base_url, timeout=self._timeout)
        return self._client

    def _new_client(self) -> httpx.Client:
        # Свежий клиент для start(): метод вызывается из фонового потока,
        # а общий кэшированный клиент не потокобезопасен.
        return httpx.Client(base_url=self._base_url, timeout=self._timeout)

    def _get_json(self, path: str) -> dict[str, Any] | None:
        try:
            response = self._get_client().get(path)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            self._warn_unavailable("Error querying Ollama %s: %s", path, exc)
            return None
        self._mark_available()
        return payload

    def _mark_available(self):
        self._unavailable_logged = False

    def _warn_unavailable(self, message, *args):
        # Опрос идёт несколько раз в секунду: одна строка на период недоступности.
        if self._unavailable_logged:
            return
        logger.warning(message, *args)
        self._unavailable_logged = True

    @staticmethod
    def _compute_ram(size: int | None, vram: int | None) -> int | None:
        """RAM = общий размер загруженной модели минус её часть в VRAM."""
        if size is None or vram is None:
            return None
        return max(0, size - vram)
