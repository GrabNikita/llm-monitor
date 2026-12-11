#!/usr/bin/env bash
# Скрипт подготовки и проверки llm-monitor.
#
# Выполняет рутинную работу разработчика: установку зависимостей, сборку
# переводов, форматирование, линт и тесты. Умеет только проверять проект
# (без изменений) и запускать приложение.
#
# Использование:
#   scripts/dev.sh            полная подготовка: sync, переводы, format, lint, test
#   scripts/dev.sh check      только проверка без изменений: format --check, lint, test
#   scripts/dev.sh run        перекомпилировать переводы и запустить приложение (GUI)
#
# pyside6-lupdate здесь не вызывается намеренно: он не извлекает динамические
# tr(переменная) и затирает записи, добавленные в .ts вручную (см. docs/i18n.md).

set -euo pipefail

# Корень репозитория вычисляется от расположения самого скрипта,
# поэтому его можно запускать из любого каталога.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

TRANSLATIONS_DIR="src/llmmon/translations"


step() {
  printf '\n\033[1;34m==> %s\033[0m\n' "$*"
}


compile_translations() {
  step "Компиляция переводов (pyside6-lrelease)"
  for ts in "$TRANSLATIONS_DIR"/*.ts; do
    uv run pyside6-lrelease "$ts"
  done
}


usage() {
  cat <<'EOF'
Скрипт подготовки и проверки llm-monitor.

Использование:
  scripts/dev.sh            полная подготовка: sync, переводы, format, lint, test
  scripts/dev.sh check      только проверка без изменений: format --check, lint, test
  scripts/dev.sh run        перекомпилировать переводы и запустить приложение (GUI)
EOF
}


setup() {
  step "Установка зависимостей (uv sync)"
  uv sync

  compile_translations

  step "Форматирование (ruff format)"
  uv run ruff format .

  step "Линт (ruff check)"
  uv run ruff check .

  step "Тесты (pytest)"
  uv run pytest
}


check() {
  step "Проверка форматирования (ruff format --check)"
  uv run ruff format --check .

  step "Линт (ruff check)"
  uv run ruff check .

  step "Тесты (pytest)"
  uv run pytest
}


run() {
  compile_translations

  step "Запуск приложения (uv run llmmon)"
  uv run llmmon
}


case "${1:-setup}" in
  setup)
    setup
    step "Готово: подготовка завершена, все проверки пройдены"
    ;;
  check)
    check
    step "Готово: все проверки пройдены"
    ;;
  run)
    run
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    echo "Неизвестная команда: $1" >&2
    usage >&2
    exit 2
    ;;
esac
