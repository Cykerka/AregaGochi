#!/usr/bin/env bash
# Установка Арыга на Linux для текущего пользователя.
#
#   ./install.sh              → ~/.local (без прав администратора)
#   ./install.sh --help
#
# Ставит приложение в PREFIX/share/aregagochi (PREFIX по умолчанию ~/.local),
# создаёт окружение с зависимостями, кладёт команду aryg в PREFIX/bin и ярлык
# в меню. Никаких служб, демонов и скрытого автозапуска: автозапуск
# включается только вручную в меню Арыга.
set -eu

PREFIX="${PREFIX:-$HOME/.local}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

APP_DIR="$PREFIX/share/aregagochi"
BIN_DIR="$PREFIX/bin"
DESKTOP_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor/256x256/apps"

usage() {
    sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
}

case "${1:-}" in
    -h|--help) usage; exit 0 ;;
    "") ;;
    *) echo "Неизвестный аргумент: $1 (см. --help)" >&2; exit 2 ;;
esac

if ! command -v python3 >/dev/null 2>&1; then
    echo "Нужен Python 3.10+ (пакет python3)." >&2
    exit 1
fi

echo "Арыг: установка в $APP_DIR"

# Останавливаем старую копию, чтобы файлы не менялись под работающим процессом.
if [ -x "$APP_DIR/.venv/bin/python" ]; then
    (cd "$APP_DIR" && .venv/bin/python -m aregagochi --stop) >/dev/null 2>&1 || true
elif [ -x "$REPO_DIR/.venv/bin/python" ] && [ -x "$REPO_DIR/scripts/run_linux.sh" ]; then
    "$REPO_DIR/scripts/run_linux.sh" --stop >/dev/null 2>&1 || true
fi

mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR"

# Копируем только то, что нужно для запуска: без .venv, .git, тестов и кэшей.
tar -C "$REPO_DIR" \
    --exclude=.git --exclude=.venv --exclude=.venv-build --exclude=wheels --exclude=__pycache__ \
    --exclude='*.pyc' --exclude=tests --exclude=dist --exclude=build \
    -cf - . | tar -C "$APP_DIR" -xf -

echo "Арыг: ставлю зависимости (первый раз это занимает минуту)..."
if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
    python3 -m venv "$APP_DIR/.venv"
fi
pip_args=()
if [ -d "$REPO_DIR/wheels" ]; then
    pip_args=(--no-index --find-links "$REPO_DIR/wheels")
fi
"$APP_DIR/.venv/bin/python" -m pip install --disable-pip-version-check "${pip_args[@]}" -r "$APP_DIR/requirements.txt" -q

# Команда aryg: запускает именно установленную копию, из любой папки.
(
cd "$APP_DIR"
.venv/bin/python -B - "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR" <<'PYTHON'
from pathlib import Path
import shlex
import sys
from aregagochi.platform.desktop_entry import exec_arg, path_value

app, binary, menu = map(Path, sys.argv[1:])
for name, title, arg in (("aryg", "Арыг", ""), ("aryg-control-hub", "Арыг Control Hub", " --hub")):
    launcher = binary / name
    launcher.write_text(
        "#!/bin/sh\n"
        f"cd {shlex.quote(str(app))} || exit 1\n"
        f'exec .venv/bin/python -m aregagochi{arg} "$@"\n',
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    entry = menu / (name + ".desktop")
    entry.write_text(
        f"[Desktop Entry]\nType=Application\nName={title}\n"
        f"Exec={exec_arg(launcher)}\nPath={path_value(app)}\nIcon={name}\n"
        "Terminal=false\nCategories=Game;\nKeywords=Арег;питомец;сценки;pet;prank;desktop;\n"
        + ("Comment=Управление Арыгом и его сценками\nStartupNotify=true\n" if arg
           else "Comment=Наглый питомец на рабочем столе\n"),
        encoding="utf-8",
    )
    entry.chmod(0o644)
PYTHON
)
cp "$APP_DIR/assets/icon.png" "$ICON_DIR/aryg.png"
cp "$APP_DIR/assets/icon.png" "$ICON_DIR/aryg-control-hub.png"

# Обновляем кэши меню/иконок, если утилиты есть. Их отсутствие — не ошибка.
command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && \
    gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true

echo
echo "Готово. Запуск:"
echo "  aryg              — Арыг на рабочем столе"
echo "  aryg --window     — отладочное окно"
echo "  aryg --stop       — остановить все запущенные копии"
echo
echo "Удалить: $REPO_DIR/uninstall.sh"
