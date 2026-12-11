from abc import ABC, abstractmethod


class BaseResourceProvider(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        """Проверяет, доступен ли провайдер на текущей машине."""

    @abstractmethod
    def get_name(self) -> str:
        """Возвращает отображаемое имя провайдера."""

    @abstractmethod
    def get_total_video_memory(self) -> int | None:
        """Возвращает общий объём видеопамяти в мегабайтах (МиБ) или None, если данные недоступны."""

    @abstractmethod
    def get_used_video_memory(self) -> int | None:
        """Возвращает занятую видеопамять в мегабайтах (МиБ) или None, если данные недоступны."""

    @abstractmethod
    def get_gpu_utilization(self) -> int | None:
        """Возвращает загрузку GPU в процентах (0–100) или None, если данные недоступны."""

    @abstractmethod
    def get_temperature(self) -> int | None:
        """Возвращает температуру GPU в градусах Цельсия или None, если данные недоступны."""
