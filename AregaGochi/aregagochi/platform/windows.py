"""Win32 через ctypes: окно-«наклейка» на рабочем столе, рабочая область, нативное меню, автозагрузка.

Идея: pygame создаёт безрамочное окно-полосу внизу экрана, а мы делаем его
«слоистым» (WS_EX_LAYERED) с цветовым ключом: все пиксели чистого чёрного цвета
становятся прозрачными — и для глаза, и для мыши (клики проходят насквозь).
Арыг рисуется с прозрачным фоном, поэтому на столе виден только он.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
from ctypes import wintypes
from pathlib import Path

user32 = ctypes.windll.user32

# --- Константы Win32 --------------------------------------------------------

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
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
MF_STRING = 0x0000
MF_CHECKED = 0x0008
MF_SEPARATOR = 0x0800
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100
SPI_GETWORKAREA = 0x0030
WM_NULL = 0x0000

# Правильные типы аргументов: без них ctypes режет 64-битные дескрипторы до int
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
user32.TrackPopupMenu.restype = wintypes.BOOL
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SetProcessDPIAware.restype = wintypes.BOOL

DESKTOP_MODE_SUPPORTED = True

AUTOSTART_NAME = "Арыг.lnk"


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


# --- Нативное всплывающее меню ---------------------------------------------

def show_menu(items, x: int, y: int, checked=()) -> int | None:
    """Всплывающее меню Windows в точке экрана (x, y).

    items: список (подпись, id) или None для разделителя.
    Возвращает id выбранного пункта или None, если меню закрыли.
    """
    hwnd = _hwnd()
    menu = user32.CreatePopupMenu()
    if not menu:
        return None
    try:
        for item in items:
            if item is None:
                user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                continue
            label, item_id = item
            flags = MF_STRING | (MF_CHECKED if item_id in checked else 0)
            user32.AppendMenuW(menu, flags, item_id, label)
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON, int(x), int(y), 0, hwnd, None)
        user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        return int(cmd) if cmd else None
    finally:
        user32.DestroyMenu(menu)


# --- Автозагрузка -------------------------------------------------------------

def _startup_dir() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def is_autostart() -> bool:
    return (_startup_dir() / AUTOSTART_NAME).is_file()


def toggle_autostart(target=None) -> bool:
    """Включить/выключить автозагрузку. Возвращает новое состояние."""
    if is_autostart():
        set_autostart(False, None)
        return False
    target = target or str(Path(__file__).resolve().parents[2] / "Aryg.bat")
    return set_autostart(True, target)


def set_autostart(enabled: bool, target) -> bool:
    """Положить/убрать ярлык в папку «Автозагрузка». Ярлык создаёт PowerShell через COM."""
    shortcut = _startup_dir() / AUTOSTART_NAME
    if not enabled:
        try:
            shortcut.unlink()
        except OSError:
            pass
        return not shortcut.exists()

    target = str(target).replace("'", "''")
    workdir = os.path.dirname(target).replace("'", "''")
    link = str(shortcut).replace("'", "''")
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{link}'); "
        f"$s.TargetPath = '{target}'; "
        f"$s.WorkingDirectory = '{workdir}'; "
        "$s.WindowStyle = 7; $s.Save()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            check=True, capture_output=True, timeout=30,
        )
    except Exception:
        return False
    return shortcut.is_file()


def is_music_playing() -> bool:
    """Играет ли сейчас музыка/видео в системе (Windows).

    Перечисляем аудиосессии через COM (IAudioSessionManager2): активная сессия
    (State=Active) есть только у приложений, которые ПРЯМО СЕЙЧАС играют звук.
    Нужен пакет comtypes (ставится вместе с игрой). Любая ошибка → False:
    Арыг просто не танцует, ничего не ломается.
    """
    try:
        import comtypes.client
        from comtypes import CLSCTX_ALL

        comtypes.CoInitialize()
        enumerator = comtypes.client.CreateObject(
            "{BCDE0395-E52F-467C-8E3D-C4579291692E}",   # MMDeviceEnumerator
            interface=comtypes.client.GetModule("mmdeviceapi.dll").IMMDeviceEnumerator,
            clsctx=CLSCTX_ALL,
        )
        endpoint = enumerator.GetDefaultAudioEndpoint(0, 1)      # eRender, eMultimedia
        manager = endpoint.Activate(
            "{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}",            # IAudioSessionManager2
            CLSCTX_ALL, None,
        )
        sessions = manager.GetSessionEnumerator()
        for i in range(sessions.GetCount()):
            if sessions.GetSession(i).GetState() == 0:            # AudioSessionStateActive
                return True
        return False
    except Exception:
        return False
