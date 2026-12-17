"""A layer surface belongs to an output, which may host many Hyprland workspaces."""
import json
import os
import subprocess


def focused_output():
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        try:
            from aregagochi.platform.focus import output
            raw = output("hyprctl", "-j", "monitors")
            monitor = next(m for m in json.loads(raw) if m["focused"])
            return monitor["name"], str(monitor["activeWorkspace"]["id"])
        except (OSError, ValueError, StopIteration, KeyError, TypeError, subprocess.SubprocessError):
            pass
    if os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        try:
            raw=subprocess.check_output(["xprop","-root","_NET_CURRENT_DESKTOP"],timeout=.4,text=True)
            return "",str(int(raw.split()[-1])+1)
        except (OSError,ValueError,IndexError,subprocess.SubprocessError):
            pass
    return "", ""



def windows_output(preferred=""):
    """Return the device name and physical bounds of the foreground display."""
    import ctypes as c
    from ctypes import wintypes as wt

    class Monitor(c.Structure):
        _fields_=[("size",wt.DWORD),("rect",wt.RECT),("work",wt.RECT),("flags",wt.DWORD),("device",wt.WCHAR*32)]
    api=c.windll.user32
    api.GetForegroundWindow.restype=wt.HWND
    api.MonitorFromWindow.restype=wt.HANDLE
    current=api.MonitorFromWindow(wt.HWND(api.GetForegroundWindow()),2)
    found=[]
    callback=c.WINFUNCTYPE(wt.BOOL,wt.HANDLE,wt.HDC,c.POINTER(wt.RECT),wt.LPARAM)
    @callback
    def visit(handle,dc,rect,param):
        info=Monitor()
        info.size=c.sizeof(info)
        if api.GetMonitorInfoW(wt.HANDLE(handle),c.byref(info)):
            r=info.rect
            found.append((info.device,(r.left,r.top,r.right-r.left,r.bottom-r.top),handle==current))
        return True
    api.EnumDisplayMonitors(None,None,visit,0)
    return next((m[:2] for m in found if m[0]==preferred),
                next((m[:2] for m in found if m[2]),("",None)))
