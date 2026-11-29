#!/usr/bin/env bash
# Запуск AregaGochi на Linux.
# ВАЖНО: файл должен храниться с LF (см. .gitattributes), иначе bash упадёт.
# Один раз сделай исполняемым: chmod +x scripts/run_linux.sh
cd "$(dirname "$0")/.."
python3 -m aregagochi
