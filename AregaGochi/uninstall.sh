#!/usr/bin/env bash
# Удаление Арыга, установленного через ./install.sh.
#
#   ./uninstall.sh            → убрать программу, ярлык и автозапуск
#   ./uninstall.sh --purge    → ещё и сохранение/лог (~/.local/share/AregaGochi)
#
# Сохранение по умолчанию остаётся: если поставишь Арыга снова, он вспомнит
# тебя. Ничего не восстанавливается после удаления и не остаётся в системе.
set -eu

PREFIX="${PREFIX:-$HOME/.local}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$PREFIX/share/aregagochi"
BIN_DIR="$PREFIX/bin"
DESKTOP_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor/256x256/apps"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
SAVE_DIR="$DATA_HOME/AregaGochi"

PURGE=0
case "${1:-}" in
    --purge) PURGE=1 ;;
    -h|--help)
        sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
    "") ;;
    *) echo "Неизвестный аргумент: $1 (см. --help)" >&2; exit 2 ;;
esac

# Сначала честно останавливаем запущенные копии.
if [ -x "$APP_DIR/.venv/bin/python" ]; then
    (cd "$APP_DIR" && .venv/bin/python -m aregagochi --stop) >/dev/null 2>&1 || true
fi

rm -rf "$APP_DIR"
rm -f "$BIN_DIR/aryg"
rm -f "$BIN_DIR/aryg-control-hub"
rm -f "$DESKTOP_DIR/aryg.desktop"
rm -f "$DESKTOP_DIR/aryg-control-hub.desktop"
rm -f "$ICON_DIR/aryg.png"
rm -f "$ICON_DIR/aryg-control-hub.png"
# Удалять только автозапуск этой установки, включая старое имя ярлыка.
for entry in "$AUTOSTART_DIR/aregagochi.desktop" "$AUTOSTART_DIR/aryg.desktop"; do
    if [ -f "$entry" ] && [ ! -L "$entry" ] && grep -Fxq 'Name=AregaGochi' "$entry" &&
        grep -Fxq -e "Path=$APP_DIR" -e "Exec=$BIN_DIR/aryg" "$entry"; then
        rm -f "$entry"
    fi
done

command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true

if [ "$PURGE" = "1" ]; then
    rm -rf "$SAVE_DIR"
    echo "Удалено вместе с сохранением: $SAVE_DIR"
else
    echo "Сохранение оставлено: $SAVE_DIR (удали вручную или запусти с --purge)"
fi

echo "Арыг удалён."
