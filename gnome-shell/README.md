# Расширение GNOME Shell для llm-monitor

Показывает в верхней панели: **загрузку GPU**, **используемую/всю видеопамять** и
**число запущенных моделей**. Данные берёт из файла
`~/.cache/llmmon/status.json`, который периодически пишет приложение
`llm-monitor` (см. `src/llmmon/status_exporter.py`).

## Установка

1. Узнай версию GNOME Shell и при необходимости добавь её в `shell-version`
   в `metadata.json`:

   ```bash
   gnome-shell --version
   ```

2. Скопируй каталог расширения в пользовательские расширения:

   ```bash
   mkdir -p ~/.local/share/gnome-shell/extensions
   cp -r gnome-shell/llmmon@local ~/.local/share/gnome-shell/extensions/
   ```

3. Перезапусти GNOME Shell (или перезайди в сессию), чтобы расширение
   появилось в списке:

   ```bash
   # в сессии Wayland: выйди и войди заново
   ```

4. Включи расширение (приложение «Расширения» / `gnome-extensions`):

   ```bash
   gnome-extensions enable llmmon@local
   ```

## Как это работает

- Приложение `llm-monitor` раз в 2 секунды записывает JSON со статусом.
- Расширение раз в 2 секунды читает файл и обновляет текст в панели.
- Если приложение не запущено или файл отсутствует — в панели будет «—».

Формат текста в панели: `GPU 2% · 0.9/12 ГБ · 1 model`.
