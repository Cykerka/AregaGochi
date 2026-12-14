#!/usr/bin/env bash
# Запуск AregaGochi из исходников на Linux.
#
#   ./scripts/run_linux.sh            → рабочий стол (Wayland layer-shell или X11)
#   ./scripts/run_linux.sh --window   → всегда обычное окно
#   ./scripts/run_linux.sh --stop     → остановить все запущенные копии
#
# Первый запуск ставит зависимости в локальный .venv (pygame, pillow, numpy).
# ВАЖНО: файл должен храниться с LF (см. .gitattributes), иначе bash упадёт.
set -eu
cd "$(dirname "$0")/.."

if [ ! -x ".venv/bin/python" ]; then
    echo "Первый запуск: создаю .venv и ставлю зависимости..."
    python3 -m venv .venv
    touch .venv/.install-pending
fi
if [ -f .venv/.install-pending ] || ! compgen -G ".venv/lib/python*/site-packages/pygame" >/dev/null; then
    pip_args=()
    if [ -d wheels ]; then
        pip_args=(--no-index --find-links wheels)
    fi
    .venv/bin/python -m pip install --disable-pip-version-check "${pip_args[@]}" -r requirements.txt
    rm -f .venv/.install-pending
fi

exec .venv/bin/python -m aregagochi "$@"
