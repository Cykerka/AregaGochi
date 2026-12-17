"""Есть ли в системе музыка — чтобы Арыг мог потанцевать.

Windows: активные аудиосессии через COM (нужен comtypes).
Linux: MPRIS через `playerctl`.
Любая ошибка → False: Арыг просто не танцует, ничего не ломается.
"""

from __future__ import annotations

import shutil
import subprocess
import sys


def is_music_playing() -> bool:
    if sys.platform.startswith("win"):
        return _windows_music_playing()
    if sys.platform.startswith("linux"):
        return _linux_music_playing()
    return False


def _linux_music_playing() -> bool:
    playerctl = shutil.which("playerctl")
    if not playerctl:
        return False
    try:
        result = subprocess.run(
            [playerctl, "--all-players", "status"], capture_output=True, text=True, timeout=.55,
        )
        return "Playing" in result.stdout
    except Exception:
        return False


def _windows_music_playing() -> bool:
    import os
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities
        comtypes.CoInitialize()
        try:
            return any(session.State == 1 and session.ProcessId not in (0, os.getpid())
                       for session in AudioUtilities.GetAllSessions())
        finally:
            comtypes.CoUninitialize()
    except Exception:
        return False
