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
            [playerctl, "status"], capture_output=True, text=True, timeout=2,
        )
        return "Playing" in result.stdout
    except Exception:
        return False


def _windows_music_playing() -> bool:
    """Активная аудиосессия (State=Active) есть только у приложений, играющих звук."""
    try:
        import comtypes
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
