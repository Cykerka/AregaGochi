#!/usr/bin/env bash
# Запуск AregaGochi на Linux.
#
#   ./scripts/run_linux.sh            → питомец на рабочем столе (если доступен
#                                       XWayland: DISPLAY + libX11/libXext + numpy),
#                                       иначе — обычное окно
#   ./scripts/run_linux.sh --window   → всегда обычное окно
#
# Первый запуск ставит зависимости в локальный .venv (pygame, pillow, numpy).
# ВАЖНО: файл должен храниться с LF (см. .gitattributes), иначе bash упадёт.
set -eu
cd "$(dirname "$0")/.."

PY=python3
if [ ! -x ".venv/bin/python" ]; then
    echo "Первый запуск: создаю .venv и ставлю зависимости..."
    python3 -m venv .venv
    .venv/bin/python -m pip install --upgrade pip -q
    .venv/bin/python -m pip install -r requirements.txt
fi

exec .venv/bin/python -m aregagochi "$@"
