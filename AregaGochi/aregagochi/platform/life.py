"""Boot identity is stable across lock, suspend and restarting the pet."""
import os
from pathlib import Path
import sys


def boot_id():
    if sys.platform.startswith("linux"):
        try:
            return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        except OSError:
            return None
    if sys.platform == "win32":
        import ctypes
        info = ctypes.create_string_buffer(64)
        if ctypes.windll.ntdll.NtQuerySystemInformation(90, info, len(info), None) == 0:
            return info.raw[:16].hex()
    return None


def first_boot_visit(folder, identity):
    if not identity:
        return False
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / ("greeted-" + identity)
    try:
        marker.touch(exist_ok=False)
    except FileExistsError:
        return False
    for old in folder.glob("greeted-*"):
        if old != marker:
            old.unlink(missing_ok=True)
    return True


def terminal_monitor(pid):
    """Follow foreground terminal descendants. Read process names, never arguments."""
    pending = [pid] if pid and pid > 1 else []
    seen = set()
    while pending and len(seen) < 128:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        base = Path("/proc") / str(current)
        try:
            if (base / "comm").read_text().strip() in {"btop","htop","top"}:
                return True
            children = base / "task" / str(current) / "children"
            pending.extend(map(int, children.read_text().split()))
        except (ValueError, OSError):
            continue
    return False


def input_recent():
    seconds = idle_seconds()
    return seconds is not None and seconds < 1.8


def idle_seconds():
    if sys.platform == "win32":
        import ctypes
        from ctypes.wintypes import DWORD
        class LastInput(ctypes.Structure):
            _fields_ = [("size", DWORD), ("tick", DWORD)]
        info = LastInput(ctypes.sizeof(LastInput), 0)
        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
            return ((ctypes.windll.kernel32.GetTickCount() - info.tick) & 0xffffffff) / 1000
    elif os.environ.get("DISPLAY") and not os.getenv("WAYLAND_DISPLAY"):
        import shutil
        import subprocess
        tool = shutil.which("xprintidle")
        if tool:
            try:
                return int(subprocess.check_output([tool], timeout=.25, stderr=subprocess.DEVNULL)) / 1000
            except (ValueError, OSError, subprocess.SubprocessError):
                pass
    return None


def session_locked():
    if sys.platform == "win32":
        import ctypes
        api = ctypes.windll.user32
        api.OpenInputDesktop.restype = ctypes.c_void_p
        handle = api.OpenInputDesktop(0, False, 0x0100)
        if not handle:
            return True
        try:
            name = ctypes.create_unicode_buffer(128)
            count = ctypes.c_ulong()
            ok = api.GetUserObjectInformationW(ctypes.c_void_p(handle), 2, name,
                                               ctypes.sizeof(name), ctypes.byref(count))
            return bool(ok and name.value.lower() != "default")
        finally:
            api.CloseDesktop(ctypes.c_void_p(handle))
    if os.environ.get("XDG_SESSION_ID"):
        import subprocess
        try:
            value = subprocess.check_output(
                ["loginctl", "show-session", os.environ["XDG_SESSION_ID"], "-p", "LockedHint", "--value"],
                text=True, timeout=.25, stderr=subprocess.DEVNULL)
            return value.strip() == "yes"
        except (OSError, subprocess.SubprocessError):
            pass
    return False


def windows_image(hwnd):
    import ctypes
    from ctypes.wintypes import DWORD, HANDLE
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = HANDLE
    pid = DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    process = kernel.OpenProcess(0x1000, False, pid)
    if not process:
        return ""
    try:
        name = ctypes.create_unicode_buffer(1024)
        size = DWORD(len(name))
        if kernel.QueryFullProcessImageNameW(HANDLE(process), 0, name, ctypes.byref(size)):
            return os.path.basename(name.value).lower()
        return ""
    finally:
        kernel.CloseHandle(HANDLE(process))
