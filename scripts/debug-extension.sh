#!/usr/bin/env bash
# Быстрая диагностика расширения GNOME Shell llmmon@local.
#
#   scripts/debug-extension.sh        состояние расширения + последние записи журнала
#   scripts/debug-extension.sh -f     следить за журналом в реальном времени (Ctrl+C — выход)
#
# Ошибки расширения в журнале выглядят как "Extension llmmon@local: ...".

set -uo pipefail

UUID="llmmon@local"
LINES=40

case "${1:-}" in
  -f|--follow) FOLLOW=1 ;;
  *) FOLLOW=0 ;;
esac

echo "=== gnome-extensions info $UUID ==="
gnome-extensions info "$UUID" 2>&1 || true

echo

if [[ "$FOLLOW" == "1" ]]; then
  echo "=== журнал (live, Ctrl+C для выхода) ==="
  journalctl --user -b -o cat --no-pager -f 2>/dev/null \
    | grep -i --line-buffered "llmmon" || true
else
  echo "=== журнал (последние $LINES записей по 'llmmon') ==="
  journalctl --user -b -o cat --no-pager 2>/dev/null \
    | grep -i "llmmon" | tail -n "$LINES" || true
fi
