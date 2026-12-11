import logging
import re
import subprocess

from llmmon.resources.providers.gpu.base_resource_provider import BaseResourceProvider

logger = logging.getLogger(__name__)


class NvidiaSMIResourceProvider(BaseResourceProvider):
    def is_available(self) -> bool:
        try:
            subprocess.run(
                ["which", "nvidia-smi"],
                capture_output=True,
                text=True,
                check=True,
            )
            return True
        except (subprocess.CalledProcessError, OSError):
            return False

    def get_name(self) -> str:
        return "nvidia-smi"

    def get_total_video_memory(self) -> int | None:
        return self._query_gpu("memory.total")

    def get_used_video_memory(self) -> int | None:
        return self._query_gpu("memory.used")

    def get_gpu_utilization(self) -> int | None:
        return self._query_gpu("utilization.gpu")

    def get_temperature(self) -> int | None:
        return self._query_gpu("temperature.gpu")

    def _query_gpu(self, field: str) -> int | None:
        """Возвращает целочисленное значение поля nvidia-smi или None при недоступности."""
        if not self.is_available():
            logger.warning("nvidia-smi is unavailable")
            return None

        try:
            result = subprocess.run(
                [
                    "nvidia-smi",
                    f"--query-gpu={field}",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
        except (subprocess.CalledProcessError, OSError) as exc:
            logger.warning("Error reading %s via nvidia-smi: %s", field, exc)
            return None

        match = re.search(r"(\d+)", result.stdout)
        if match is None:
            logger.warning("Could not parse nvidia-smi output: %r", result.stdout)
            return None

        return int(match.group(1))
