"""Платформенный слой: что умеет текущая ОС.

Windows — окно-«наклейка» поверх рабочего стола, нативное меню, автозагрузка.
Остальные ОС — заглушки: режим питомца там недоступен, игра открывается окном.
"""

import sys

if sys.platform.startswith("win"):
    from aregagochi.platform.windows import (  # noqa: F401
        DESKTOP_MODE_SUPPORTED,
        apply_desktop_window,
        get_window_pos,
        get_work_area,
        is_autostart,
        is_music_playing,
        make_dpi_aware,
        set_always_on_top,
        set_autostart,
        show_menu,
        toggle_autostart,
    )
else:
    DESKTOP_MODE_SUPPORTED = False

    def make_dpi_aware() -> None:
        pass

    def get_work_area() -> tuple[int, int, int, int]:
        import pygame
        width, height = pygame.display.get_desktop_sizes()[0]
        return 0, 0, width, max(0, height - 60)

    def get_window_pos() -> tuple[int, int]:
        return 0, 0

    def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
        pass

    def set_always_on_top(enabled: bool) -> None:
        pass

    def show_menu(items, x: int, y: int, checked=()) -> int | None:
        return None

    def is_autostart() -> bool:
        return False

    def is_music_playing() -> bool:
        return False

    def set_autostart(enabled: bool, target) -> bool:
        return False

    def toggle_autostart(target=None) -> bool:
        return False
