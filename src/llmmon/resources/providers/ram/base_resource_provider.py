from abc import ABC, abstractmethod


class BaseResourceProvider(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        """Проверяет, доступен ли провайдер на текущей машине."""

    @abstractmethod
    def get_name(self) -> str:
        """Возвращает отображаемое имя провайдера."""

    @abstractmethod
    def get_total_memory(self) -> int | None:
        """Возвращает общий объём оперативной памяти в мегабайтах (МиБ) или None, если данные недоступны."""

    @abstractmethod
    def get_used_memory(self) -> int | None:
        """Возвращает используемую оперативную память в мегабайтах (МиБ) или None, если данные недоступны."""

    @abstractmethod
    def get_temperature(self) -> int | None:
        """Возвращает температуру ОЗУ в градусах Цельсия или None, если данные недоступны."""

    @abstractmethod
    def get_total_swap(self) -> int | None:
        """Возвращает общий объём свопа в мегабайтах (МиБ) или None, если данные недоступны."""

    @abstractmethod
    def get_used_swap(self) -> int | None:
        """Возвращает используемый объём свопа в мегабайтах (МиБ) или None, если данные недоступны."""
