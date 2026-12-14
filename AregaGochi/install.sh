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
cat > "$BIN_DIR/aryg" <<EOF
#!/bin/sh
cd "$APP_DIR" || exit 1
exec "$APP_DIR/.venv/bin/python" -m aregagochi "\$@"
EOF
chmod +x "$BIN_DIR/aryg"

cat > "$BIN_DIR/aryg-control-hub" <<EOF
#!/bin/sh
cd "$APP_DIR" || exit 1
exec "$APP_DIR/.venv/bin/python" -m aregagochi --hub
EOF
chmod +x "$BIN_DIR/aryg-control-hub"

# Ярлык в меню приложений. Exec — обычная команда, без хитростей.
cat > "$DESKTOP_DIR/aryg.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Арыг
Comment=Наглый питомец на рабочем столе
Exec=$BIN_DIR/aryg
Path=$APP_DIR
Icon=aryg
Terminal=false
Categories=Game;
Keywords=pet;prank;desktop;
EOF
chmod 644 "$DESKTOP_DIR/aryg.desktop"

cp "$APP_DIR/assets/icon.png" "$ICON_DIR/aryg.png"

cat > "$DESKTOP_DIR/aryg-control-hub.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Арыг Control Hub
Comment=Управление Арыгом и его сценками
Exec=$BIN_DIR/aryg-control-hub
Path=$APP_DIR
Icon=aryg-control-hub
Terminal=false
StartupNotify=true
Categories=Game;Utility;
Keywords=Арыг;питомец;сценки;
EOF
chmod 644 "$DESKTOP_DIR/aryg-control-hub.desktop"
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
