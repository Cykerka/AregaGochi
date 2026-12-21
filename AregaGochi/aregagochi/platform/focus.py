"""Read foreground window metadata for desktop encounters."""
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path
from aregagochi.core.reactions import EXACT, GAMES, PROFILES, classify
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
    return app in GAMES or (pause_fullscreen and full), app == "monitor"


def cinema(title):
    # Deliberately narrow. No URLs, network traffic, history or title in Signals.
    return bool(re.search(r"(?<![a-zа-я0-9])(?:hd[ ._-]?rezka|хд[ ._-]?резка)(?![a-zа-я0-9])",
                          title, re.I))


# Only a profile leaves the foreground probe. Match the site label, not video keywords.
SITES = {"youtube music":"music", "youtube":"youtube", "twitch":"twitch",
         "roblox":"obby", "github":"editor", "discord":"discord", "telegram web":"telegram",
         "spotify":"music", "gmail":"office", "google docs":"office", "google документы":"office",
         "figma":"paint", "chatgpt":"lab", "steam":"steam", "whatsapp":"telegram"}


def browser_profile(title):
    title = (title or "").strip().strip('"').casefold()
    if cinema(title):
        return "cinema"
    parts = re.split(r" +[-–—|·•] +", title)
    for label in reversed(parts):
        key = SITES.get(re.sub(r"^\(\d+\) +", "", label))
        if key in PROFILES:
            return key
    return "browser"


def active_app(display=None):
    return focused_window(display)[:2]


def game_profile(*names):
    for name in names:
        key = classify(name)
        if key in GAMES and key != "game":
            return key
    return ""


def linux_game(pid):
    """Resolve a wrapper window through its process and bounded child tree."""
    if type(pid) is not int or pid <= 1:
        return ""
    pending, seen = [pid], set()
    while pending and len(seen) < 32:
        current = pending.pop()
        if current in seen or current <= 1:
            continue
        seen.add(current)
        base = Path("/proc") / str(current)
        try:
            name = (base / "comm").read_text(errors="replace").strip()
        except OSError:
            continue
        try:
            executable = (base / "exe").readlink().name
        except OSError:
            executable = ""
        key = game_profile(name, executable)
        if key:
            return key
        try:
            children = base / "task" / str(current) / "children"
            pending.extend(map(int, children.read_text().split()))
        except (OSError, ValueError):
            pass
    return ""


def running_game():
    """Fallback for generic game windows. Ambiguous matches stay generic."""
    matches = set()

    def names():
        if sys.platform == "win32":
            import psutil
            try:
                for task in psutil.process_iter(["name"], ad_value=None):
                    yield task.info["name"] or ""
            except psutil.Error:
                raise OSError("Process list unavailable") from None
        else:
            with os.scandir("/proc") as entries:
                for entry in entries:
                    if not entry.name.isdigit():
                        continue
                    try:
                        if entry.stat().st_uid == os.getuid():
                            yield (Path(entry.path)/"comm").read_text(errors="replace").strip()
                    except OSError:
                        continue

    try:
        for name in names():
            key = EXACT.get(name.lower().removesuffix(".exe"))
            if key in GAMES and key != "game":
                matches.add(key)
                if len(matches) > 1:
                    return ""
    except (ImportError, OSError):
        return ""
    return next(iter(matches), "")


def focused_window(display=None, cinema_titles=False):
    """Return only the profile, fullscreen flag and an ephemeral native handle."""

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
                return "monitor", False, 0
            key = classify(image)
            if key in ("", "game", "other"):
                key = game_profile(name.value) or key
            if hwnd == own or name.value in {"Progman", "WorkerW", "Shell_TrayWnd"}:
                return "", False, 0
            if key == "browser" and cinema_titles:
                title = create_unicode_buffer(1024)
                if api.GetWindowTextW(HWND(hwnd), title, len(title)):
                    key = browser_profile(title.value)
            if image in ("java.exe", "javaw.exe"):
                if name.value == "LWJGL":
                    key = classify("minecraft")
                elif name.value == "GLFW30":
                    title = create_unicode_buffer(64)
                    if api.GetWindowTextW(HWND(hwnd), title, len(title)) and title.value.startswith("Minecraft"):
                        key = classify("minecraft")
            return key, full, hwnd
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            info = json.loads(output("hyprctl", "-j", "activewindow"))
            pid = info.get("pid", 0)
            fullscreen = info.get("fullscreen") == 2
            app = info.get("class", "").lower()
            key = classify(app)
            if key in ("", "other", "game"):
                key = game_profile(info.get("initialClass") or "") or key
            if key == "browser" and cinema_titles:
                key = browser_profile(info.get("title", ""))
            elif app in ("glfw-application", "java", "javaw") and info.get("title", "").startswith("Minecraft"):
                key = classify("minecraft")
        elif os.environ.get("DISPLAY"):
            active = output("xprop", "-root", "_NET_ACTIVE_WINDOW").split()[-1]
            if not active.startswith("0x") or active == "0x0":
                return "", False, 0
            props = output("xprop", "-id", active, "WM_CLASS", "_NET_WM_STATE", "_NET_WM_PID")
            pid = next((int(line.split()[-1]) for line in props.splitlines() if line.startswith("_NET_WM_PID") and line.split()[-1].isdigit()), 0)
            fullscreen = "_NET_WM_STATE_FULLSCREEN" in props
            app = props.splitlines()[0].lower()
            classes = re.findall('"([^"]+)"', app)
            keys = [classify(v) for v in reversed(classes)]
            key = game_profile(*classes) or next((k for k in keys if k not in ("", "other")), keys[0] if keys else "")
            java = key == "other" and any(c in ("java", "javaw", "glfw-application") for c in classes)
            if java or (key == "browser" and cinema_titles):
                try:
                    raw = output("xprop", "-id", active, "_NET_WM_NAME")
                    title = raw.split(" = ", 1)[-1].strip('"')
                    if not java:
                        key = browser_profile(title)
                    elif title.startswith("Minecraft"):
                        key = classify("minecraft")
                except (OSError, subprocess.SubprocessError, UnicodeError):
                    pass  # Optional probe must not lose the fullscreen flag.
        else:
            return "", False, 0
        manager = any(token in app for token in ("systemmonitor", "system-monitor", "taskmgr", "lxtask", "xfce4-taskmanager"))
        if not manager and key in ("", "other", "game"):
            key = linux_game(pid) or key
        if key in ("terminal", "other"):
            manager = manager or terminal_monitor(pid)
        return ("monitor", False, 0) if manager else (key, fullscreen, pid)
    except (OSError, subprocess.SubprocessError, ValueError, IndexError, TypeError, AttributeError):
        return "", False, 0


def closed(handle):
    if sys.platform == "win32":
        from ctypes import windll, c_void_p
        return not windll.user32.IsWindow(c_void_p(handle))
    try:
        os.kill(handle, 0)  # Query the PID only. No signal is delivered.
    except ProcessLookupError:
        return True
    except (OSError, OverflowError):
        pass
    return False


class Departures:
    """Do not confuse Alt-Tab with closing an app. Watch only a few recent handles."""
    def __init__(self):
        self.recent = {}

    @property
    def playing(self):
        return any(profile in GAMES and profile != "game" for profile, _ in self.recent.values())

    def sample(self, key, handle, now):
        if key in PROFILES and type(handle) is int and handle > 1:
            self.recent.pop(handle, None)
            self.recent[handle] = key, now
        if len(self.recent) > 8:
            oldest = next((h for h, (p, _) in self.recent.items() if p not in GAMES),
                          next(iter(self.recent)))
            del self.recent[oldest]
        result = ""
        for token, (profile, seen) in tuple(self.recent.items()):
            if token == handle:
                continue
            # Keep tracking known games across Alt-Tab until the game closes.
            if now - seen > 45 and (profile not in GAMES or profile == "game"):
                del self.recent[token]
            elif closed(token):
                del self.recent[token]
                if profile != key:
                    result = profile
        return result
