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

2. **Провайдеры моделей** (`src/llmmon/models/providers/`) — единый интерфейс `BaseModelProvider`: `is_available()`, `get_name()`, `list_installed()`, `list_running()`, `start()`, `stop()`. Тип `Model` (имя, источник, размер/VRAM/RAM в байтах, признак `can_control`). Реализованы `OllamaProvider` и `LlamaCppProvider` (HTTP API `llama-server` в router mode: `/models`, `/models/load`, `/models/unload`; по умолчанию `http://127.0.0.1:9931`). `ModelProviderRegistry` объединяет провайдеры для списка моделей, трея и экспорта статуса.

Структура файлов — в `AGENTS.md` (раздел «Структура проекта»).

## Этапы

### Этап 0 — Окружение
- [x] Директория проекта и git-репозиторий + GitHub remote (`GrabNikita/llm-monitor`).
- [x] `uv` установлен (0.13.10); созданы `pyproject.toml`, `.python-version`, `README.md`, `.gitignore`.
- [x] Установка зависимостей — `uv sync` (выполнено разработчиком).
- [x] VSCode: `launch.json`, настройки.

### Этап 1 — Каркас (MVP)
- [x] `QApplication` + `QMainWindow` (`__main__.py`, `window.py`).
- [x] `QSystemTrayIcon` (`tray.py`): иконка (загрузка GPU + число моделей), tooltip, меню «Открыть окно»/«Выход».

### Этап 2 — Ресурсы компьютера (MVP)
- [x] GPU через `pynvml` (fallback `nvidia-smi`, иначе «—»): всего/используемая видеопамять + загрузка GPU.
- [x] Панель индикаторов сверху окна, обновление по таймеру (3 раза/с).
- [ ] CPU/RAM через `psutil`.
- [x] Температура GPU: провайдеры + строка «Температура GPU» в панели ресурсов.

### Этап 3 — Провайдер Ollama (MVP)
- [x] `models/providers/base.py` — интерфейс `BaseModelProvider` + тип `Model`.
- [x] `models/providers/ollama.py` — `/api/tags` (список), `/api/ps` (запущенные + VRAM/RAM), старт (загрузка, keep_alive по умолчанию Ollama), стоп (`ollama stop`).

### Этап 4 — Список моделей в окне (MVP)
- [x] `models/models_renderer.py` — список моделей (имя, источник, размер, статус, VRAM/RAM, кнопка Старт/Стоп), запущенные сверху; подключён в `window.py`.

### Этап 5 — Показатели в трее (MVP)
- [x] Иконка с цифрами: загрузка GPU (%) + число запущенных моделей; tooltip с полной строкой.
- [x] Температура GPU в tooltip и меню трея.
- [ ] RAM% и температура GPU в иконке трея.

### Этап 6 — Полировка и упаковка (после MVP)
- [ ] Уведомления о старте/стопе, настройки (интервалы, каталоги GGUF), single-instance.
- [ ] (опц.) PyInstaller-бинарь + `.desktop` + автозапуск.
- [x] Второй провайдер: llama.cpp (router mode, список/старт/стоп через HTTP API).

### Этап 7 — Локализация (i18n)
- [x] `i18n.py` — применение `QTranslator` + рассылка `QEvent.LanguageChange`; `settings/settings_page.py` — выбор/сохранение языка в `QSettings` (дефолт `en`).
- [x] Пользовательские строки на английском и обёрнуты в `tr()`; имя продукта и имена провайдеров — identity-перевод (в `ru` остаются английскими).
- [x] Главное окно на `QStackedWidget` (`window.py`): страницы «ресурсы»/«настройки»; переключение — шестерёнкой из тулбара `toolbar.py`.
- [x] Настройки `settings/settings_page.py`: выбор языка радио-кнопками, применяется сразу (без OK/Cancel).
- [x] Логи переведены на английский.
- [x] `src/llmmon/translations/llmmon_ru.ts` заполнен; правила работы с переводами — в `docs/i18n.md`.
- [x] Юнит-тесты выбора языка `tests/test_settings.py`.
- [ ] Скомпилировать `.qm` и проверить переключение вживую (разработчик).

## Текущий статус

- Репозиторий клонирован в `~/VSCodeProjects/llm-monitor`; remote `origin` = `git@github.com:GrabNikita/llm-monitor.git`.
- Этап 0 завершён: `uv sync` выполнен (`.venv` с зависимостями), лишний `venv/` удалён.
- Каркас окна (Этап 1): `QApplication` + `QMainWindow` готовы (`__main__.py`, `window.py`); системный трей реализован (`tray.py`).
- GPU-часть Этапа 2 реализована (файлы перенесены в `src/llmmon/resources/providers/gpu/`, чтобы отдельно добавить провайдеры CPU и RAM):
  - `BaseResourceProvider` + провайдеры `PynvmlResourceProvider` (NVML) и `NvidiaSMIResourceProvider` (fallback `nvidia-smi`).
  - `ResourcesRenderer` — панель сверху окна (GPU-виджет в `resources/gpu/gpu_resources_widget.py`), строки по левому краю: имя провайдера, загрузка GPU, всего/используемая видеопамять. Опрос 3 раза/с через `QTimer`; graceful-деградация (при недоступности — «—», WARNING-лог, без падения).
  - Юнит-тесты обоих провайдеров (`tests/test_pynvml_resource_provider.py`, `tests/test_nvidia_smi_resource_provider.py`).
  - Температура GPU: `get_temperature()` в интерфейсе и обоих провайдерах (NVML — `nvmlDeviceGetTemperature`, `nvidia-smi` — `temperature.gpu`, иначе `None`), строка «Температура GPU: {} °C» в `GpuResourcesWidget`; перевод в `llmmon_ru.ts`.
- RAM-часть Этапа 2 (частично): интерфейс `src/llmmon/resources/providers/ram/base_resource_provider.py` (`BaseResourceProvider`: `is_available`, `get_name`, `get_total_memory`, `get_used_memory`, `get_temperature`, `get_total_swap`, `get_used_swap`; объём — в МиБ, как у GPU; своп реализован внутри RAM-провайдера: psutil — `swap_memory()`, procfs — `SwapTotal`/`SwapFree` (занято = total − free), hwmon — `None`). Реализация температуры ОЗУ — `ram/hwmon_resource_provider.py` (`HwmonResourceProvider`): сканирует `/sys/class/hwmon` в поисках датчика DIMM (драйверы `spd5118`/`ee1004`/`dimm`, метки DIMM/RAM/SPD); у большинства потребительских DIMM датчика нет → `None` («—» в UI, WARNING один раз). Провайдеры общего/занятого объёма: `ram/psutil_resource_provider.py` (`PsutilResourceProvider`: `psutil.virtual_memory()`, МиБ) и fallback `ram/procfs_resource_provider.py` (`ProcfsResourceProvider`: разбор `/proc/meminfo`, занято = MemTotal − MemAvailable, без внешних зависимостей); температура — `None` у обоих, её читает hwmon-провайдер; graceful-деградация. Выбор провайдера — `ram/select.py`: `select_ram_provider()` возвращает один провайдер на все функции, первый прошедший `is_available()`: psutil → /proc/meminfo → hwmon → None (провайдер, не поддерживающий отдельную метрику, например температуру у psutil/procfs, возвращает по ней None). Тесты `tests/test_ram_temperature.py`, `tests/test_psutil_resource_provider.py`, `tests/test_procfs_resource_provider.py`, `tests/test_ram_provider_select.py`. UI: `ResourcesRenderer` показывает RAM второй колонкой рядом с GPU (колонки 50/50): провайдер, всего/используется памяти, всего/используется свопа, температура ОЗУ; новые строки добавлены в `llmmon_ru.ts` (имена провайдеров psutil, /proc/meminfo, hwmon — identity-перевод вручную). Порядок пар в колонке RAM — «используется» над «всего», как в колонке GPU.
- CPU-часть Этапа 2 (провайдеры + UI): интерфейс `src/llmmon/resources/providers/cpu/base_resource_provider.py` (`BaseResourceProvider`: `is_available`, `get_name`, `get_cpu_utilization` (0–100 %), `get_temperature` (°C)) и две реализации: `cpu/psutil_resource_provider.py` (`PsutilResourceProvider`: `psutil.cpu_percent(interval=None)`, температура — `psutil.sensors_temperatures()` с приоритетом `coretemp`/`k10temp`/`zenpower`/`cpu_thermal`/`soc_thermal`/`acpitz` и меток Package/Tctl/Tdie, иначе `None`) и fallback `cpu/procfs_resource_provider.py` (`ProcfsResourceProvider`: `/proc/stat`, загрузка по разнице двух снимков busy/total, первый вызов возвращает `None`; температура — `None`). При недоступности/ошибке — `None` и WARNING, без падения. Выбор — `cpu/select.py`: `select_cpu_provider()` возвращает первый доступный провайдер (psutil → /proc/stat → None) на все метрики. Тесты `tests/test_psutil_cpu_resource_provider.py`, `tests/test_procfs_cpu_resource_provider.py`, `tests/test_cpu_provider_select.py`. UI: `ResourcesRenderer` показывает CPU третьей колонкой во втором ряду под GPU и ОЗУ (50% ширины: имя провайдера, загрузка CPU, температура CPU); новые строки добавлены в `llmmon_ru.ts` (`/proc/stat` — identity-перевод). В трей подключён: строка «CPU: загрузка · температура» в tooltip и в меню трея; в `status.json` — поля `cpu` и строка `cpu_display` для расширения GNOME.
- Локализация (Этап 7) реализована в коде: `i18n.py` (применение `QTranslator`), `settings/settings_page.py` (выбор/сохранение языка в `QSettings` + UI радио-кнопками, применяется сразу), главное окно на `QStackedWidget` (`window.py`) с переключением страниц через шестерёнку из тулбара `toolbar.py`, английские логи, `llmmon_ru.ts` заполнен, правила — в `docs/i18n.md`, тест `tests/test_settings.py`. `.qm` компилируется (`pyside6-lrelease`), осталось проверить переключение вживую.
- Добавлен скрипт `scripts/dev.sh` для подготовки и проверки: полный цикл (sync, сборка переводов, форматирование, линт, тесты), `check` — только проверка без изменений, `run` — запуск GUI.
- Этап 3 (реализован): интерфейс `src/llmmon/models/providers/base.py` (`BaseModelProvider` + `Model`) и провайдер `src/llmmon/models/providers/ollama.py` — `/api/tags` → `list_installed()`, `/api/ps` → `list_running()` (VRAM/RAM), `start` загрузкой без keep_alive (дефолт Ollama), `stop` через `ollama stop`; graceful-деградация (нет Ollama → `[]`/`False` + WARNING). Тесты `tests/test_base_model_provider.py`, `tests/test_ollama_provider.py`.
- Этап 4 (реализован): `src/llmmon/models/models_renderer.py` — единый список моделей (имя, источник, размер, статус, VRAM/RAM, кнопка Старт/Стоп), запущенные сверху независимо от источника; опрос 1 раз/с, перерисовка только при изменении данных. Подключён в `window.py` под панелью ресурсов. Кнопки — иконки (play/stop с tooltip), во время старт/стоп — анимированный спиннер, действия выполняются в фоновом потоке (`QThreadPool`). Тест `tests/test_models_renderer.py` (мёрдж/сортировка).
- Трей (Этап 1/5, частично): `src/llmmon/tray.py` — `QSystemTrayIcon` с иконкой (в центре — загрузка GPU, кольцом по краю — занятость VRAM), полная картина в tooltip (GPU, температура GPU, VRAM, число запущенных моделей) и меню: все ресурсы GPU одной строкой «GPU: загрузка · температура · VRAM used/total в GB» (процент VRAM из текста убран) + «Открыть окно»/«Выход»; опрос 1 раз/2 с; закрытие окна сворачивает его в трей. Выбор GPU-провайдера вынесен в `resources/providers/gpu/select.py` (переиспользуется панелью ресурсов и треем). Тест `tests/test_gpu_provider_select.py`. Ресурсы ОЗУ в меню: вторая строка «RAM: used/total · swap used/total в GB» (формат пар — тот же, что у VRAM, `tr("RAM: {} · {}")` добавлена в `llmmon_ru.ts`); данные читаются `select_ram_provider()` и при сбое дают «—». Ресурсы CPU: строка «CPU: загрузка · температура» в tooltip и третья строка меню (`select_cpu_provider()`, `tr("CPU: {} · {}")` в `llmmon_ru.ts`); на иконке CPU пока не выводится.
- Расширение GNOME Shell: `src/llmmon/status_exporter.py` пишет статус (загрузка GPU, VRAM, ОЗУ и своп, CPU, число запущенных моделей) в `~/.cache/llmmon/status.json`; в JSON добавлены поля `ram` (`name`, `used_memory`, `total_memory`, `used_swap`, `total_swap`) и готовая строка `ram_display` («RAM used/total · swap used/total» в ГиБ, тот же формат, что у VRAM), провайдер ОЗУ — `select_ram_provider()`; поля `cpu` (`name`, `utilization`, `temperature`) и строка `cpu_display` («CPU загрузка% · температура °C», провайдер — `select_cpu_provider()`); при отсутствии провайдера или сбое — «—». Расширение `gnome-shell/llmmon@local/` читает файл и выводит текст в верхнюю панель, дописывая `ram_display` и `cpu_display` к `display` (старые файлы без этих полей показывают только GPU). Клик по индикатору создаёт файл-маркер `show-window`, а `src/llmmon/window_watcher.py` показывает окно приложения. Тест `tests/test_status_exporter.py`.
- Провайдер llama.cpp: `src/llmmon/models/providers/llama_cpp.py` — работа с `llama-server` в router mode: `GET /models` (установленные + статусы), `POST /models/load` и `POST /models/unload?wait=1` (старт/стоп); `source` — `llama.cpp`. При недоступности сервера — `[]`/`False` и WARNING-лог. `is_available()` проверяет `/models`. Размер модели берётся из `meta.size` (fallback — `path`), VRAM/RAM — из `memory.effective`, если сервер их отдаёт. Ответ 503 во время загрузки модели считается временной недоступностью; предупреждения при недоступности (и у Ollama тоже) пишутся один раз за период и сбрасываются после восстановления. Single-model llama-server (модель задана через `-m`/`-hf`) определяется по ответу без статусов и показывается как запущенная модель, но старт/стоп для него недоступны: в списке вместо кнопки выводится иконка замка с подсказкой про single-model режим. Тесты `tests/test_llama_cpp_provider.py`.
- Несколько источников моделей: `src/llmmon/models/providers/registry.py` — `ModelProviderRegistry` объединяет Ollama и llama.cpp для `ModelsRenderer`, трея и `status_exporter`; старт/стоп маршрутизируется по источнику, ошибка одного провайдера не ломает остальные. `ModelsRenderer` хранит состояние кнопок по паре (источник, имя), чтобы одинаковые имена из разных источников не конфликтовали. Тесты `tests/test_model_provider_registry.py`.
- Страница настроек (`settings/settings_page.py`) переведена на привычный layout: слева `QListWidget` с разделами настроек, справа `QStackedWidget` с контентом выбранного раздела (строка списка соответствует странице стека). Разделы: «Language» (радио-кнопки EN/RU, применяется сразу; открывается по умолчанию) и «GPU». Страница только встраивает виджет раздела GPU (`GpuSettingWidget` из `settings/gpu_settings.py`). На старте первая строка списка выделена (`setCurrentRow(0)`), поэтому раздел «Language» сразу подсвечен как активный. Заголовки разделов переводятся через `retranslate_ui()` (исходный текст хранится в `UserRole`); новые разделы добавляются вызовом `_add_section()`.
- Логика настроек GPU инкапсулирована в `GpuSettings` (`src/llmmon/settings/gpu_settings.py`): хранение в `QSettings`, список доступных провайдеров, установка значений с сигналом `changed`; рендер раздела — `GpuSettingWidget` в том же модуле `gpu_settings.py` (отдельного `gpu_setting.py` нет). Первым полем идёт combo «Предпочтительный провайдер GPU» со списком провайдеров, прошедших `is_available()` на этом устройстве; за ним — чекбокс «Показывать ресурсы GPU в главном окне» (по умолчанию — да) и отдельные чекбоксы показа каждого показателя виджета: загрузка GPU, температура GPU, используемая видеопамять и общий объём видеопамяти (все по умолчанию включены; ключи `gpu/show_*_in_window`). Изменения сохраняются в `QSettings` и применяются сразу: `GpuSettings.changed` → `GpuResourcesWidget.apply_gpu_settings()` (перевыбор провайдера, скрытие/показ GPU и отдельных показателей), `TrayIcon.apply_gpu_settings()` и `StatusExporter.apply_gpu_settings()` (перевыбор провайдера). Настройки показа пока действуют только в главном окне; в трее и `StatusExporter` GPU остаётся (отдельные настройки — позже). `select_gpu_provider()` учитывает предпочтительного провайдера; при недоступности — WARNING и автовыбор (NVML → nvidia-smi → None); `available_gpu_providers()` возвращает все доступные провайдеры. Тесты `tests/test_gpu_settings.py` (дефолты, roundtrip отдельных показателей, сигнал и список провайдеров), обновлён `tests/test_gpu_provider_select.py` (изолированный `QSettings`, кейсы предпочтительного провайдера). Новые строки в `llmmon_ru.ts` (нужна перегенерация `.qm`).
- Файлы настроек перенесены в `src/llmmon/settings/` (`settings_page.py`, `gpu_settings.py`). Виджет ресурсов GPU вынесен в `src/llmmon/resources/gpu/gpu_resources_widget.py` (`GpuResourcesWidget`): собственный опрос провайдера, отрисовка, скрытие по настройке (общее и по каждому показателю), перевод; `ResourcesRenderer` отвечает за RAM/CPU и встраивает GPU-виджет. Переводы GPU-строк перенесены в контекст `GpuResourcesWidget`.
- Тулбар (`toolbar.py`): иконка кнопки зависит от текущей страницы — на странице ресурсов шестерёнка («Settings»), на странице настроек крестик («Close settings» / «Закрыть настройки»); обновление по сигналу `QStackedWidget.currentChanged`, резервная иконка из символа (⚙/✕) при отсутствии темы. Новый текст добавлен в `llmmon_ru.ts` (нужна перегенерация `.qm`).
- Не сделано: RAM% и температура GPU в иконке трея; настройка адреса llama-server в UI; отдельные настройки отображения GPU в трее и `StatusExporter`.

## Следующие шаги (по порядку)

0. Проверить переключение EN/RU вживую (Этап 7; `.qm` собирается скриптом `scripts/dev.sh`).
1. Доделать Этап 5: RAM% и температура GPU в иконке трея — MVP готов.
2. Затем Этап 6 (llama.cpp уже реализован).
