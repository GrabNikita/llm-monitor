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
| Локализация (i18n) | **Qt Linguist** (`.ts`/`.qm`): базовый язык английский, переключатель EN/RU на странице настроек, выбор в `QSettings`; имя продукта и имена провайдеров проходят через `tr()` (в русской версии остаются английскими); логи — на английском |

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

1. **Ресурсные провайдеры GPU** (`src/llmmon/resources/providers/gpu/`) — реализованы:
   - `BaseResourceProvider` — интерфейс: `is_available()`, `get_name()`, `get_total_video_memory()`, `get_used_video_memory()` (в МиБ), `get_gpu_utilization()` (в %).
   - `PynvmlResourceProvider` — основной (NVML через `pynvml`).
   - `NvidiaSMIResourceProvider` — fallback (подпроцесс `nvidia-smi`).
   - Выбор провайдера: NVML → nvidia-smi → «—». При недоступности методы возвращают `None`, UI показывает «—».

2. **Провайдеры моделей** (`src/llmmon/models/providers/`) — единый интерфейс `BaseModelProvider`: `is_available()`, `get_name()`, `list_installed()`, `list_running()`, `start()`, `stop()`. Тип `Model` (имя, источник, размер/VRAM/RAM в байтах). Реализован `OllamaProvider`; llama.cpp — позже.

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
- [x] `models/providers/base.py` — интерфейс `BaseModelProvider` + тип `Model`.
- [x] `models/providers/ollama.py` — `/api/tags` (список), `/api/ps` (запущенные + VRAM/RAM), старт (загрузка, keep_alive по умолчанию Ollama), стоп (`ollama stop`).

### Этап 4 — Список моделей в окне (MVP)
- [x] `models/models_renderer.py` — список моделей (имя, источник, размер, статус, VRAM/RAM, кнопка Старт/Стоп), запущенные сверху; подключён в `window.py`.

### Этап 5 — Показатели в трее (MVP)
- [ ] Иконка с цифрами (RAM%, temp, число моделей) + tooltip.

### Этап 6 — Полировка и упаковка (после MVP)
- [ ] Уведомления о старте/стопе, настройки (интервалы, каталоги GGUF), single-instance.
- [ ] (опц.) PyInstaller-бинарь + `.desktop` + автозапуск.
- [ ] Второй провайдер: llama.cpp.

### Этап 7 — Локализация (i18n)
- [x] `i18n.py` — применение `QTranslator` + рассылка `QEvent.LanguageChange`; `settings_page.py` — выбор/сохранение языка в `QSettings` (дефолт `en`).
- [x] Пользовательские строки на английском и обёрнуты в `tr()`; имя продукта и имена провайдеров — identity-перевод (в `ru` остаются английскими).
- [x] Главное окно на `QStackedWidget` (`window.py`): страницы «ресурсы»/«настройки»; переключение — шестерёнкой из тулбара `toolbar.py`.
- [x] Настройки `settings_page.py`: выбор языка радио-кнопками, применяется сразу (без OK/Cancel).
- [x] Логи переведены на английский.
- [x] `src/llmmon/translations/llmmon_ru.ts` заполнен; правила работы с переводами — в `docs/i18n.md`.
- [x] Юнит-тесты выбора языка `tests/test_settings.py`.
- [ ] Скомпилировать `.qm` и проверить переключение вживую (разработчик).

## Текущий статус

- Репозиторий клонирован в `~/VSCodeProjects/llm-monitor`; remote `origin` = `git@github.com:GrabNikita/llm-monitor.git`.
- Этап 0 завершён: `uv sync` выполнен (`.venv` с зависимостями), лишний `venv/` удалён.
- Каркас окна (Этап 1, частично): `QApplication` + `QMainWindow` готовы (`__main__.py`, `window.py`); системный трей не сделан.
- GPU-часть Этапа 2 реализована (файлы перенесены в `src/llmmon/resources/providers/gpu/`, чтобы отдельно добавить провайдеры CPU и RAM):
  - `BaseResourceProvider` + провайдеры `PynvmlResourceProvider` (NVML) и `NvidiaSMIResourceProvider` (fallback `nvidia-smi`).
  - `ResourcesRenderer` — панель сверху окна, строки по левому краю: имя провайдера, загрузка GPU, всего/используемая видеопамять. Опрос 3 раза/с через `QTimer`; graceful-деградация (при недоступности — «—», WARNING-лог, без падения).
  - Юнит-тесты обоих провайдеров (`tests/test_pynvml_resource_provider.py`, `tests/test_nvidia_smi_resource_provider.py`).
- Локализация (Этап 7) реализована в коде: `i18n.py` (применение `QTranslator`), `settings_page.py` (выбор/сохранение языка в `QSettings` + UI радио-кнопками, применяется сразу), главное окно на `QStackedWidget` (`window.py`) с переключением страниц через шестерёнку из тулбара `toolbar.py`, английские логи, `llmmon_ru.ts` заполнен, правила — в `docs/i18n.md`, тест `tests/test_settings.py`. `.qm` компилируется (`pyside6-lrelease`), осталось проверить переключение вживую.
- Добавлен скрипт `scripts/dev.sh` для подготовки и проверки: полный цикл (sync, сборка переводов, форматирование, линт, тесты), `check` — только проверка без изменений, `run` — запуск GUI.
- Этап 3 (реализован): интерфейс `src/llmmon/models/providers/base.py` (`BaseModelProvider` + `Model`) и провайдер `src/llmmon/models/providers/ollama.py` — `/api/tags` → `list_installed()`, `/api/ps` → `list_running()` (VRAM/RAM), `start` загрузкой без keep_alive (дефолт Ollama), `stop` через `ollama stop`; graceful-деградация (нет Ollama → `[]`/`False` + WARNING). Тесты `tests/test_base_model_provider.py`, `tests/test_ollama_provider.py`.
- Этап 4 (реализован): `src/llmmon/models/models_renderer.py` — единый список моделей (имя, источник, размер, статус, VRAM/RAM, кнопка Старт/Стоп), запущенные сверху независимо от источника; опрос 1 раз/с, перерисовка только при изменении данных. Подключён в `window.py` под панелью ресурсов. Кнопки — иконки (play/stop с tooltip), во время старт/стоп — анимированный спиннер, действия выполняются в фоновом потоке (`QThreadPool`). Тест `tests/test_models_renderer.py` (мёрдж/сортировка).
- Не сделано: CPU/RAM (`psutil`), температура GPU, системный трей, показатели в трее.

## Следующие шаги (по порядку)

0. Проверить переключение EN/RU вживую (Этап 7; `.qm` собирается скриптом `scripts/dev.sh`).
1. Доделать Этап 1: системный трей (`QSystemTrayIcon`).
2. Доделать Этап 2: CPU/RAM через `psutil`, температура GPU.
3. Сделать трей-показатели (Этап 5) — MVP готов.
4. Затем Этап 6 и llama.cpp.
