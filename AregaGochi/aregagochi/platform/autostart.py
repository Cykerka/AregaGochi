"""Пользовательский автозапуск с отключением из меню.

Linux: XDG autostart (`~/.config/autostart/aregagochi.desktop`).
Windows: ярлык в папке «Автозагрузка» (`%APPDATA%/.../Startup`).

Это обычный автозапуск приложения: его видно в системе, он не восстанавливается
после удаления и отключается из меню Арыга или удалением файла.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from aregagochi import config
from aregagochi.platform.desktop_entry import exec_arg, path_value

LINUX_NAME = "aregagochi.desktop"
WINDOWS_NAME = "Aryg.lnk"


def _is_windows() -> bool:
    return sys.platform.startswith("win")


def launcher_argv() -> list[str]:
    """Как запустить это же приложение (сборка PyInstaller или исходники)."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    exe = Path(sys.executable)
    if _is_windows() and exe.name.lower() == "python.exe":
        windowed = exe.with_name("pythonw.exe")
        if windowed.is_file():
            exe = windowed
    return [str(exe), "-m", "aregagochi"]


def working_dir() -> str:
    """Рабочая папка автозапуска: рядом с exe в сборке, корень проекта в исходниках."""
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve().parent)
    return str(config.PROJECT_ROOT)


def _linux_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config_home) / "autostart" / LINUX_NAME


def _linux_entries() -> list[Path]:
    """Recognize prior user installations without claiming unrelated launchers."""
    current = _linux_path()
    previous = current.with_name("aryg.desktop")
    entries = [current] if current.is_file() else []
    try:
        if previous.is_file() and not previous.is_symlink():
            lines = previous.read_text(encoding="utf-8").splitlines()
            if "Name=AregaGochi" in lines:
                entries.append(previous)
    except (OSError, UnicodeError):
        pass
    return entries


def _windows_path() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return (
        Path(appdata) / "Microsoft" / "Windows" / "Start Menu"
        / "Programs" / "Startup" / WINDOWS_NAME
    )


def is_autostart() -> bool:
    if _is_windows():
        return _windows_path().is_file()
    return bool(_linux_entries())


def configure_once(store, *, installer_managed=False):
    """Honor the Windows installer checkbox and subsequent manual removal."""
    if store.get("autostart_configured"):
        return
    if installer_managed or is_autostart() or set_autostart(True):
        store.put("autostart_configured", True)


def set_autostart(enabled: bool) -> bool:
    if _is_windows():
        return _set_windows(enabled)
    return _set_linux(enabled)


def toggle_autostart() -> bool:
    """Переключить автозапуск. Возвращает новое состояние (а не успех записи)."""
    wanted = not is_autostart()
    set_autostart(wanted)
    return is_autostart()


# --- Linux ------------------------------------------------------------------


def _set_linux(enabled: bool) -> bool:
    path = _linux_path()
    existing = _linux_entries()
    if not enabled:
        for entry in existing:
            try:
                entry.unlink()
            except OSError:
                pass
        return not _linux_entries()
    if existing:
        return True

    argv = launcher_argv()
    try:
        exec_line = " ".join(map(exec_arg, argv))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=AregaGochi\n"
            "Comment=Арыг на рабочем столе\n"
            f"Exec={exec_line}\n"
            f"Path={path_value(working_dir())}\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
    except (OSError, ValueError):
        return False
    return path.is_file()


# --- Windows ----------------------------------------------------------------


def _set_windows(enabled: bool) -> bool:
    shortcut = _windows_path()
    if not enabled:
        try:
            shortcut.unlink()
        except OSError:
            pass
        return not shortcut.exists()

    argv = launcher_argv()
    target = argv[0].replace("'", "''")
    arguments = subprocess.list2cmdline(argv[1:]).replace("'", "''")
    workdir = working_dir().replace("'", "''")
    link = str(shortcut).replace("'", "''")
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{link}'); "
        f"$s.TargetPath = '{target}'; "
        f"$s.Arguments = '{arguments}'; "
        f"$s.WorkingDirectory = '{workdir}'; "
        "$s.WindowStyle = 7; $s.Save()"
    )
    try:
        shortcut.parent.mkdir(parents=True, exist_ok=True)
        flags = 0
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            flags = subprocess.CREATE_NO_WINDOW   # без мигающего консольного окна
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            check=True, capture_output=True, timeout=30,
            creationflags=flags,
        )
    except Exception:
        return False
    return shortcut.is_file()
