"""Единый интерфейс источника локальных моделей (Ollama, llama.cpp, ...)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    """Одна локальная модель и её текущее потребление ресурсов."""

    name: str
    source: str  # имя источника (Ollama, llama.cpp, ...)
    size: int | None = None  # размер на диске, байты
    vram: int | None = None  # занятая видеопамять, байты
    ram: int | None = None  # занятая RAM, байты
    can_control: bool = True  # можно ли запускать/останавливать модель


class BaseModelProvider(ABC):
    """Интерфейс источника моделей; каждый источник — отдельный провайдер."""

    @abstractmethod
    def is_available(self) -> bool:
        """Проверяет, доступен ли источник на текущей машине."""

    @abstractmethod
    def get_name(self) -> str:
        """Возвращает отображаемое имя источника."""

    @abstractmethod
    def list_installed(self) -> list[Model]:
        """Возвращает установленные модели (имя, источник, размер на диске)."""

    @abstractmethod
    def list_running(self) -> list[Model]:
        """Возвращает запущенные модели (имя, источник, занятую VRAM/RAM)."""

    @abstractmethod
    def start(self, name: str) -> bool:
        """Запускает модель по имени; True при успехе, False при сбое."""

    @abstractmethod
    def stop(self, name: str) -> bool:
        """Останавливает модель по имени; True при успехе, False при сбое."""
