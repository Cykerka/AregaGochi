"""Read foreground window metadata for desktop encounters."""
import json
import os
import socket
import subprocess
import sys
from aregagochi.platform.life import terminal_monitor, windows_image


def output(*args):
    # Avoid launching hyprctl for every sample. Request only read-only metadata.
    if args[0] == "hyprctl" and os.getenv("XDG_RUNTIME_DIR"):
        try:
            path = os.path.join(os.environ["XDG_RUNTIME_DIR"], "hypr",
                                os.environ["HYPRLAND_INSTANCE_SIGNATURE"], ".socket.sock")
            with socket.socket(socket.AF_UNIX) as sock:
                sock.settimeout(.25)
                sock.connect(path)
                sock.sendall(("j/" + args[-1]).encode())
                data = bytearray()
                while len(data) < 1048576:
                    chunk = sock.recv(16384)
                    if not chunk:
                        break
                    data.extend(chunk)
                return data.decode()
        except (OSError, KeyError):
            pass
    return subprocess.check_output(args, timeout=.25, stderr=subprocess.DEVNULL, text=True)


def foreground(pause_fullscreen=True):
    app, full = active_app()
    return app == "game" or (pause_fullscreen and full), app == "monitor"


def active_app(display=None):
    from aregagochi.core.context import classify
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
            if display is None:
                import pygame
                display = pygame.display.get_wm_info().get("window"), pygame.display.get_desktop_sizes()
            own, sizes = display
            full = (hwnd != own and name.value not in {"Progman", "WorkerW", "Shell_TrayWnd"}
                    and (rect.right - rect.left, rect.bottom - rect.top) in sizes)
            image = windows_image(hwnd)
            if name.value.lower() == "taskmanagerwindow" or image == "taskmgr.exe":
                return "monitor", False
            return classify(image), full
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            info = json.loads(output("hyprctl", "-j", "activewindow"))
            pid = info.get("pid", 0)
            fullscreen = info.get("fullscreen") == 2
            app = info.get("class", "").lower()
        elif os.environ.get("DISPLAY"):
            active = output("xprop", "-root", "_NET_ACTIVE_WINDOW").split()[-1]
            if not active.startswith("0x") or active == "0x0":
                return "", False
            props = output("xprop", "-id", active, "WM_CLASS", "_NET_WM_STATE", "_NET_WM_PID")
            pid = next((int(line.split()[-1]) for line in props.splitlines() if line.startswith("_NET_WM_PID") and line.split()[-1].isdigit()), 0)
            fullscreen = "_NET_WM_STATE_FULLSCREEN" in props
            app = props.splitlines()[0].lower()
        else:
            return "", False
        manager = any(token in app for token in ("systemmonitor", "system-monitor", "taskmgr", "lxtask", "xfce4-taskmanager"))
        manager = manager or terminal_monitor(pid)
        return ("monitor", False) if manager else (classify(app), fullscreen)
    except (OSError, subprocess.SubprocessError, ValueError, IndexError, TypeError, AttributeError):
        return "", False
