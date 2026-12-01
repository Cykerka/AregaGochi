"""Платформенный слой: окно на рабочем столе, автозапуск, музыка.

Всё, что зависит от ОС, живёт здесь. Остальной код получает готовые
функции и не знает, Windows это или Linux.

  * Windows: прозрачное окно через цветовой ключ (platform/windows.py).
  * Linux:   оверлей выбирает app.py — Wayland layer-shell
             (platform/linux_wayland.py) или X11/XWayland
             (platform/linux_x11.py).
  * Автозапуск и «играет ли музыка» — общие для обеих ОС
    (platform/autostart.py, platform/music.py).

Флаг DESKTOP_MODE_SUPPORTED говорит, умеет ли ОС вообще держать Арыга
на рабочем столе. Если оверлей не открылся, app.py честно откроется окном.
"""

from __future__ import annotations

import sys

from aregagochi.platform.autostart import (  # noqa: F401
    is_autostart,
    set_autostart,
    toggle_autostart,
)
from aregagochi.platform.music import is_music_playing  # noqa: F401

if sys.platform.startswith("win"):
    from aregagochi.platform.windows import (  # noqa: F401
        DESKTOP_MODE_SUPPORTED,
        apply_desktop_window,
        get_window_pos,
        get_work_area,
        make_dpi_aware,
        set_always_on_top,
    )
elif sys.platform.startswith("linux"):
    # На Linux оверлей пробуется в app.py: Wayland layer-shell, затем X11.
    DESKTOP_MODE_SUPPORTED = True

    def make_dpi_aware() -> None:
        """На Linux координаты X и так логические — ничего делать не нужно."""
        return None

    def get_work_area() -> tuple[int, int, int, int]:
        """Экран целиком; без pygame (до init) — разумное приближение."""
        try:
            import pygame
            width, height = pygame.display.get_desktop_sizes()[0]
        except Exception:
            return 0, 0, 0, 0
        return 0, 0, width, height

    def get_window_pos() -> tuple[int, int]:
        return 0, 0

    def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
        """Окно на Linux создаёт сам оверлей — здесь ничего не нужно."""
        return None

    def set_always_on_top(enabled: bool) -> None:
        return None
else:
    DESKTOP_MODE_SUPPORTED = False

    def make_dpi_aware() -> None:
        return None

    def get_work_area() -> tuple[int, int, int, int]:
        try:
            import pygame
            width, height = pygame.display.get_desktop_sizes()[0]
        except Exception:
            return 0, 0, 0, 0
        return 0, 0, width, height

    def get_window_pos() -> tuple[int, int]:
        return 0, 0

    def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
        return None

    def set_always_on_top(enabled: bool) -> None:
        return None
