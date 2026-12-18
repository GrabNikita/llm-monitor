from abc import ABC, abstractmethod


class BaseResourceProvider(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        """Проверяет, доступен ли провайдер на текущей машине."""

    @abstractmethod
    def get_name(self) -> str:
        """Возвращает отображаемое имя провайдера."""

    @abstractmethod
    def get_cpu_utilization(self) -> int | None:
        """Возвращает загрузку CPU в процентах (0–100) или None, если данные недоступны."""

    @abstractmethod
    def get_temperature(self) -> int | None:
        """Возвращает температуру CPU в градусах Цельсия или None, если данные недоступны."""
