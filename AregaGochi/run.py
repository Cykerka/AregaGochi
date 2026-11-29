"""Точка входа: python run.py

Основной способ запуска — `python -m aregagochi` (см. aregagochi/__main__.py).
Этот файл существует, чтобы игру можно было запустить двойным кликом
на Windows и `python run.py` на Linux. Логики здесь нет и быть не должно.
"""

from aregagochi.app import main

if __name__ == "__main__":
    main()
