"""Запуск пакета: python -m aregagochi

Это основная точка входа игры (работает одинаково на Windows и Linux).
"""

import sys

# The GTK3 tray must not load SDL, NumPy and the rendering stack.
if "--tray" in sys.argv[1:]:
    from aregagochi.ui.tray import run as main
else:
    from aregagochi.app import main

if __name__ == "__main__":
    main()
