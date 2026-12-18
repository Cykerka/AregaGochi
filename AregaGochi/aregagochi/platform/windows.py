"""Win32 через ctypes: прозрачное окно-«наклейка» на рабочем столе.

Идея: pygame создаёт безрамочное окно на весь экран, а мы делаем его
«слоистым» (WS_EX_LAYERED) с цветовым ключом: все пиксели чистого чёрного
цвета становятся прозрачными — и для глаза, и для мыши (клики проходят
насквозь). Арыг рисуется с прозрачным фоном, поэтому на столе виден только он.

Меню, автозапуск и определение музыки живут в общих модулях
(platform/autostart.py, platform/music.py, ui/desktop_scene.py) — здесь
только окно, потому что оно у каждой ОС своё.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32

# --- Константы Win32 --------------------------------------------------------

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
LWA_COLORKEY = 0x00000001
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_FRAMECHANGED = 0x0020
SWP_NOACTIVATE = 0x0010
SPI_GETWORKAREA = 0x0030

# Правильные типы аргументов: без них ctypes режет 64-битные дескрипторы до int
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SetProcessDPIAware.restype = wintypes.BOOL

DESKTOP_MODE_SUPPORTED = True


# --- Окно --------------------------------------------------------------------

def _hwnd() -> int:
    import pygame  # локально, чтобы модуль грузился без pygame в тестах
    return pygame.display.get_wm_info()["window"]


def make_dpi_aware() -> None:
    """Чтобы координаты были в реальных пикселях, а не в «виртуальных» при масштабировании."""
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


def get_work_area() -> tuple[int, int, int, int]:
    """Экран без панели задач: (left, top, right, bottom)."""
    rect = wintypes.RECT()
    if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return rect.left, rect.top, rect.right, rect.bottom
    import pygame
    width, height = pygame.display.get_desktop_sizes()[0]
    return 0, 0, width, max(0, height - 60)


def get_window_pos() -> tuple[int, int]:
    rect = wintypes.RECT()
    user32.GetWindowRect(_hwnd(), ctypes.byref(rect))
    return rect.left, rect.top


def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
    """Сделать окно pygame прозрачной наклейкой: без рамки, без панели задач, без фокуса."""
    hwnd = _hwnd()
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    cr_key = colorkey[0] | (colorkey[1] << 8) | (colorkey[2] << 16)
    user32.SetLayeredWindowAttributes(hwnd, cr_key, 0, LWA_COLORKEY)
    set_always_on_top(always_on_top)
    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)


def set_always_on_top(enabled: bool) -> None:
    user32.SetWindowPos(
        _hwnd(), HWND_TOPMOST if enabled else HWND_NOTOPMOST,
        0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
    )


def pointer_pos():
    # A colour-keyed pixel passes mouse motion through to the window below.
    point = wintypes.POINT()
    if user32.GetCursorPos(ctypes.byref(point)) and user32.ScreenToClient(
            wintypes.HWND(_hwnd()), ctypes.byref(point)):
        return point.x, point.y
    import pygame
    return pygame.mouse.get_pos()


def buttons_pressed():
    return tuple(bool(user32.GetAsyncKeyState(key) & 0x8000) for key in (1, 4, 2))
