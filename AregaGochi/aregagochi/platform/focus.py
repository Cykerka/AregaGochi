"""Read foreground window metadata for desktop encounters."""
import json
import os
import subprocess
import sys
from aregagochi.platform.life import terminal_monitor, windows_image


def output(*args):
    return subprocess.check_output(args, timeout=.25, stderr=subprocess.DEVNULL, text=True)


def foreground(pause_fullscreen=True):
    try:
        if sys.platform == "win32":
            from ctypes import byref, create_unicode_buffer, windll
            from ctypes.wintypes import RECT, HWND
            api = windll.user32
            api.GetForegroundWindow.restype = HWND
            hwnd = api.GetForegroundWindow()
            name = create_unicode_buffer(256)
            api.GetClassNameW(HWND(hwnd), name, len(name))
            rect = RECT()
            api.GetWindowRect(HWND(hwnd), byref(rect))
            import pygame
            own = pygame.display.get_wm_info().get("window")
            full = (hwnd != own and name.value not in {"Progman", "WorkerW", "Shell_TrayWnd"}
                    and (rect.right - rect.left, rect.bottom - rect.top) in pygame.display.get_desktop_sizes())
            manager = name.value.lower() == "taskmanagerwindow" or windows_image(hwnd) == "taskmgr.exe"
            return full and not manager, manager
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            info = json.loads(output("hyprctl", "-j", "activewindow"))
            pid = info.get("pid", 0)
            fullscreen = info.get("fullscreen") == 2
            app = info.get("class", "").lower()
        elif os.environ.get("DISPLAY"):
            active = output("xprop", "-root", "_NET_ACTIVE_WINDOW").split()[-1]
            if not active.startswith("0x") or active == "0x0":
                return False, False
            props = output("xprop", "-id", active, "WM_CLASS", "_NET_WM_STATE", "_NET_WM_PID")
            pid = next((int(line.split()[-1]) for line in props.splitlines() if line.startswith("_NET_WM_PID") and line.split()[-1].isdigit()), 0)
            fullscreen = "_NET_WM_STATE_FULLSCREEN" in props
            app = props.splitlines()[0].lower()
        else:
            return False, False
        game = any(token in app for token in ("steam_app_", "gamescope", "minecraft"))
        manager = any(token in app for token in ("systemmonitor", "system-monitor", "taskmgr", "lxtask", "xfce4-taskmanager"))
        manager = manager or terminal_monitor(pid)
        return game or (pause_fullscreen and fullscreen and not manager), manager
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return False, False
