# plan.md — llm-monitor

План и текущий статус проекта. Актуализируй этот файл после каждого завершённого этапа.

## Цель

Монитор локальных LLM-моделей для Linux-десктопа:

- в системном трее — % занятой RAM, температура GPU, число запущенных моделей;
- главное окно (по клику из трея) — сверху индикаторы ресурсов компьютера (CPU/RAM/GPU), ниже список всех установленных локальных моделей с подписанным **источником** (Ollama, llama.cpp и т.д.);
- в строке каждой модели — кнопка Старт/Стоп и сколько ресурсов модель занимает.

## Зафиксированные решения

| Вопрос | Решение |
|---|---|
| Технологический стек | **Python + PySide6 (Qt6)**, `uv`, `psutil`, `pynvml`, `httpx`; dev: `ruff`, `pytest` |
| Среда разработки | VSCode (расширения: Python, Ruff) |
| Локация проекта | `~/VSCodeProjects/llm-monitor` |
| Git | локальный репозиторий + GitHub `GrabNikita/llm-monitor` (клон уже есть, SSH) |
| Источники в первом релизе | **только Ollama**; llama.cpp — вторым провайдером |
| Объём первой итерации | **MVP**: трей + ресурсы + список моделей Ollama со старт/стоп |
| Драйвер NVIDIA | работает (580.178.04), чинить не нужно |
| Локализация (i18n) | **Qt Linguist** (`.ts`/`.qm`): базовый язык английский, переключатель EN/RU в меню окна, выбор в `QSettings`; имя продукта и имена провайдеров проходят через `tr()` (в русской версии остаются английскими); логи — на английском |

## Факты об окружении (проверено)

- Ubuntu 26.04.1 LTS, GNOME на **Wayland**; расширение `ubuntu-appindicators@ubuntu.com` установлено.
- GPU: **NVIDIA RTX 3060** (`nvidia-smi` работает: 38 °C, 12 ГБ VRAM).
- Python: 3.14.4 (системный).
- `uv`: 0.13.10 (`~/.local/bin/uv`).
- PySide6 под Python 3.14 доступен с версии **6.10** (6.10.1 поддерживает 3.14 официально) — откат на 3.13 не требуется.
- Пакет NVML на PyPI — **`nvidia-ml-py`** (импортируется как `pynvml`).
- Ollama: 0.40.18, демон на `http://127.0.0.1:11434`.
- RAM 16 ГБ, CPU 16 потоков.

## Архитектура

Два вида провайдеров с единым интерфейсом:

1. **Ресурсные провайдеры GPU** (`src/llmmon/resources/providers/`) — реализованы:
   - `BaseResourceProvider` — интерфейс: `is_available()`, `get_name()`, `get_total_video_memory()`, `get_used_video_memory()` (в МиБ), `get_gpu_utilization()` (в %).
   - `PynvmlResourceProvider` — основной (NVML через `pynvml`).
   - `NvidiaSMIResourceProvider` — fallback (подпроцесс `nvidia-smi`).
   - Выбор провайдера: NVML → nvidia-smi → «—». При недоступности методы возвращают `None`, UI показывает «—».

2. **Провайдеры моделей** — `list_installed()`, `list_running()`, `start()`, `stop()`, метрики на модель. Ещё не реализованы (Этап 3): Ollama, затем llama.cpp.

Структура файлов — в `AGENTS.md` (раздел «Структура проекта»).

## Этапы

### Этап 0 — Окружение
- [x] Директория проекта и git-репозиторий + GitHub remote (`GrabNikita/llm-monitor`).
- [x] `uv` установлен (0.13.10); созданы `pyproject.toml`, `.python-version`, `README.md`, `.gitignore`.
- [x] Установка зависимостей — `uv sync` (выполнено разработчиком).
- [x] VSCode: `launch.json`, настройки.

### Этап 1 — Каркас (MVP)
- [x] `QApplication` + `QMainWindow` (`__main__.py`, `window.py`).
- [ ] `QSystemTrayIcon` (иконка, tooltip, меню «Открыть окно»/«Выход»).

### Этап 2 — Ресурсы компьютера (MVP)
- [x] GPU через `pynvml` (fallback `nvidia-smi`, иначе «—»): всего/используемая видеопамять + загрузка GPU.
- [x] Панель индикаторов сверху окна, обновление по таймеру (3 раза/с).
- [ ] CPU/RAM через `psutil`.
- [ ] Температура GPU.

### Этап 3 — Провайдер Ollama (MVP)
- [ ] `providers/base.py` + `providers/ollama.py`.
- [ ] `/api/tags` (список), `/api/ps` (запущенные + VRAM/RAM), старт/стоп.

### Этап 4 — Список моделей в окне (MVP)
- [ ] Таблица: имя, источник, размер, статус, VRAM/RAM, кнопка Старт/Стоп.

### Этап 5 — Показатели в трее (MVP)
- [ ] Иконка с цифрами (RAM%, temp, число моделей) + tooltip.

### Этап 6 — Полировка и упаковка (после MVP)
- [ ] Уведомления о старте/стопе, настройки (интервалы, каталоги GGUF), single-instance.
- [ ] (опц.) PyInstaller-бинарь + `.desktop` + автозапуск.
- [ ] Второй провайдер: llama.cpp.

### Этап 7 — Локализация (i18n)
- [x] `src/llmmon/i18n.py`: `QTranslator` + выбор языка в `QSettings` (дефолт `en`), `set_language()` рассылает `QEvent.LanguageChange`.
- [x] Пользовательские строки на английском и обёрнуты в `tr()`: `window.py`, `resources_renderer.py`.
- [x] Меню `Language` (EN/RU) вынесено в `language_menu.py`; имя продукта и имена провайдеров проходят через `tr()` (в `ru` остаются английскими).
- [x] Логи переведены на английский.
- [x] `src/llmmon/translations/llmmon_ru.ts` заполнен (identity для продукта/провайдеров, русский для остального).
- [x] Юнит-тесты выбора языка `tests/test_i18n.py`.
- [ ] Скомпилировать `.qm` и проверить переключение вживую (разработчик).

## Текущий статус

- Репозиторий клонирован в `~/VSCodeProjects/llm-monitor`; remote `origin` = `git@github.com:GrabNikita/llm-monitor.git`.
- Этап 0 завершён: `uv sync` выполнен (`.venv` с зависимостями), лишний `venv/` удалён.
- Каркас окна (Этап 1, частично): `QApplication` + `QMainWindow` готовы (`__main__.py`, `window.py`); системный трей не сделан.
- GPU-часть Этапа 2 реализована:
  - `BaseResourceProvider` + провайдеры `PynvmlResourceProvider` (NVML) и `NvidiaSMIResourceProvider` (fallback `nvidia-smi`).
  - `ResourcesRenderer` — панель сверху окна, строки по левому краю: имя провайдера, загрузка GPU, всего/используемая видеопамять. Опрос 3 раза/с через `QTimer`; graceful-деградация (при недоступности — «—», WARNING-лог, без падения).
  - Юнит-тесты обоих провайдеров (`tests/test_pynvml_resource_provider.py`, `tests/test_nvidia_smi_resource_provider.py`).
- Локализация (Этап 7) реализована в коде: `i18n.py` (дефолт `en`, выбор в `QSettings`, переключение через `QTranslator`), `tr()` в `window.py`/`resources_renderer.py`, меню `Language` (EN/RU) вынесено в `language_menu.py`, английские логи, `llmmon_ru.ts` заполнен, тест выбора языка `tests/test_i18n.py`. Осталось разработчику: скомпилировать `.qm` (`pyside6-lrelease`) и проверить переключение вживую.
- Не сделано: CPU/RAM (`psutil`), температура GPU, системный трей, провайдер Ollama, список моделей, показатели в трее.

## Следующие шаги (по порядку)

0. Скомпилировать `.qm` и проверить переключение EN/RU вживую (Этап 7): `uv run pyside6-lrelease src/llmmon/translations/llmmon_ru.ts`.
1. Доделать Этап 1: системный трей (`QSystemTrayIcon`).
2. Доделать Этап 2: CPU/RAM через `psutil`, температура GPU.
3. Написать провайдер Ollama (Этап 3) и окно со списком (Этап 4).
4. Сделать трей-показатели (Этап 5) — MVP готов.
5. Затем Этап 6 и llama.cpp.
