import logging
from typing import Any

from llmmon.resources.providers.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)

_BYTES_PER_MIB = 1024 * 1024


class PynvmlResourceProvider(BaseResourceProvider):
    """Провайдер ресурсов GPU через NVML (пакет nvidia-ml-py, импорт pynvml)."""

    def __init__(self):
        self._pynvml: Any | None = None
        self._handle: Any | None = None

    def is_available(self) -> bool:
        return self._ensure_initialized()

    def get_name(self) -> str:
        return "NVML (pynvml)"

    def get_total_video_memory(self) -> int | None:
        info = self._get_memory_info()
        if info is None:
            return None
        return int(info.total) // _BYTES_PER_MIB

    def get_used_video_memory(self) -> int | None:
        info = self._get_memory_info()
        if info is None:
            return None
        return int(info.used) // _BYTES_PER_MIB

    def get_gpu_utilization(self) -> int | None:
        utilization = self._get_utilization()
        if utilization is None:
            return None
        return int(utilization.gpu)

    def _ensure_initialized(self) -> bool:
        """Инициализирует NVML один раз и кэширует handle первого GPU."""
        if self._handle is not None:
            return True

        try:
            import pynvml
        except ImportError:
            logger.warning("pynvml недоступен, GPU-ресурсы не читаются")
            return False

        try:
            pynvml.nvmlInit()
            if pynvml.nvmlDeviceGetCount() == 0:
                logger.warning("NVML не обнаружил GPU")
                pynvml.nvmlShutdown()
                return False
            self._pynvml = pynvml
            self._handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            return True
        except pynvml.NVMLError as exc:
            logger.warning("Ошибка инициализации NVML: %s", exc)
            return False

    def _get_memory_info(self) -> Any:
        if not self._ensure_initialized():
            return None

        pynvml = self._pynvml
        handle = self._handle
        if pynvml is None or handle is None:
            return None

        try:
            return pynvml.nvmlDeviceGetMemoryInfo(handle)
        except pynvml.NVMLError as exc:
            logger.warning("Ошибка чтения видеопамяти через NVML: %s", exc)
            return None

    def _get_utilization(self) -> Any:
        if not self._ensure_initialized():
            return None

        pynvml = self._pynvml
        handle = self._handle
        if pynvml is None or handle is None:
            return None

        try:
            return pynvml.nvmlDeviceGetUtilizationRates(handle)
        except pynvml.NVMLError as exc:
            logger.warning("Ошибка чтения загрузки GPU через NVML: %s", exc)
            return None
