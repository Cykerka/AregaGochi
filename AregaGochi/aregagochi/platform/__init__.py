"""Платформенный слой (Windows / Linux): прозрачное окно, рабочая область, меню, автозагрузка."""

from aregagochi.platform.base import (  # noqa: F401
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
