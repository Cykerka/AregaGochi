"""Платформенный слой (Windows / Linux): прозрачное окно, рабочая область, меню, автозагрузка.

Linux: если есть XWayland (DISPLAY) + libX11/libXext + numpy — доступен режим
«питомец на рабочем столе» (platform/linux_x11.py). Нет — игра открывается окном.
"""

from __future__ import annotations

import sys

if sys.platform.startswith("win"):
    from aregagochi.platform.windows import (  # noqa: F401
        DESKTOP_MODE_SUPPORTED,
        apply_desktop_window,
        get_window_pos,
        get_work_area,
        is_autostart,
        make_dpi_aware,
        set_always_on_top,
        set_autostart,
        show_menu,
        toggle_autostart,
    )
elif sys.platform.startswith("linux"):
    from aregagochi.platform import linux_x11

    if linux_x11.available():
        from aregagochi.platform.linux_x11 import (  # noqa: F401
            DESKTOP_MODE_SUPPORTED,
            apply_desktop_window,
            get_window_pos,
            get_work_area,
            is_autostart,
            is_music_playing,
            make_dpi_aware,
            open_overlay,
            pointer_pos,
            buttons_pressed,
            pump_frame,
            overlay_broken,
            set_always_on_top,
            set_autostart,
            show_menu,
            toggle_autostart,
        )
    else:
        DESKTOP_MODE_SUPPORTED = False

        def make_dpi_aware() -> None:
            return None

        def get_work_area() -> tuple[int, int, int, int]:
            import pygame
            width, height = pygame.display.get_desktop_sizes()[0]
            return 0, 0, width, max(0, height - 60)

        def get_window_pos() -> tuple[int, int]:
            return 0, 0

        def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
            return None

        def set_always_on_top(enabled: bool) -> None:
            return None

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
