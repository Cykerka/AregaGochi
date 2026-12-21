"""Desktop sensors on a worker. All I/O is local and bounded."""
import os
import socket
import struct
import sys
import threading
import time
from pathlib import Path

from aregagochi.core.context import Signals
from aregagochi.platform.focus import Departures, focused_window, running_game
from aregagochi.core.reactions import GAMES
from aregagochi.platform.life import idle_seconds, session_locked
from aregagochi.platform.music import is_music_playing
from aregagochi.platform.workspaces import focused_output


class IdleNotifications:
    """Separate read-only Wayland client. Bind seat v1 and ext-idle-notify v1 or v2.

    No input device is requested. Three timeout objects send only idled/resumed.
    Object IDs 1 display, 2 registry, 3–4 seat/notifier in advertised order, 5–7 notifications.
    """
    def __init__(self, minutes):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(.3)
        self.buffer = bytearray()
        self.bound = {}
        self.thresholds = {5: min(120, minutes * 30), 6: minutes * 60, 7: 10}
        self.idle = 0
        try:
            self.sock.connect(str(Path(os.environ["XDG_RUNTIME_DIR"]) / os.environ["WAYLAND_DISPLAY"]))
            self.send(1, 1, struct.pack("=I", 2))
            self.sock.setblocking(False)
        except Exception:
            self.sock.close()
            raise

    def send(self, obj, op, body):
        self.sock.sendall(struct.pack("=II", obj, ((len(body)+8) << 16) | op) + body)

    def event(self, obj, op, body):
        if obj == 1 and op == 0:
            raise OSError("Wayland protocol error")
        if obj == 2 and op == 0:
            name, length = struct.unpack_from("=II", body)
            interface = body[8:8+length-1]
            if interface in (b"wl_seat", b"ext_idle_notifier_v1") and interface not in self.bound:
                # Client IDs must be consecutive. Compositors advertise in either order.
                target = 3 + len(self.bound)
                version = 1
                if interface == b"ext_idle_notifier_v1":
                    offset = 8 + ((length + 3) & ~3)
                    if len(body) >= offset + 4:
                        version = min(2, struct.unpack_from("=I", body, offset)[0])
                    # v2 measures input even when a media player inhibits screen blanking.
                    self.notification_op = 2 if version >= 2 else 1
                self.send(2, 0, struct.pack("=II", name, length) + interface.ljust((length+3)&~3, b"\0")
                          + struct.pack("=II", version, target))
                self.bound[interface] = target
                if len(self.bound) == 2:
                    for item, threshold in self.thresholds.items():
                        self.send(self.bound[b"ext_idle_notifier_v1"], self.notification_op,
                                  struct.pack("=III", item, int(threshold*1000), self.bound[b"wl_seat"]))
        elif obj in self.thresholds:
            self.idle = max(self.idle, self.thresholds[obj]) if op == 0 else 0

    def read(self):
        try:
            data = self.sock.recv(65536)
            if not data:
                raise OSError("Wayland closed")
            self.buffer.extend(data)
        except BlockingIOError:
            pass
        while len(self.buffer) >= 8:
            obj, header = struct.unpack_from("=II", self.buffer)
            length = header >> 16
            if length < 8:
                raise OSError("Invalid packet")
            if length > len(self.buffer):
                break
            self.event(obj, header & 65535, bytes(self.buffer[8:length]))
            del self.buffer[:length]
        return self.idle if len(self.bound) == 2 else None


class CastEvents:
    def __init__(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(.3)
        try:
            self.sock.connect(str(Path(os.environ["XDG_RUNTIME_DIR"]) / "hypr" /
                                  os.environ["HYPRLAND_INSTANCE_SIGNATURE"] / ".socket2.sock"))
            self.sock.setblocking(False)
        except Exception:
            self.sock.close()
            raise
        self.partial = b""
        self.started = None

    def read(self):
        try:
            data = self.sock.recv(65536)
            if not data:
                raise OSError("Hyprland closed")
            *lines, self.partial = (self.partial + data).split(b"\n")
            for line in lines:
                if line.startswith(b"screencast>>"):
                    self.started = time.monotonic() if line.startswith(b"screencast>>1,") else None
        except BlockingIOError:
            pass
        # Ignore screenshots and other very short captures.
        return self.started is not None and time.monotonic() - self.started >= 3


class Sensors:
    def __init__(self, display=None):
        self.display = display
        self.snapshot = None
        self.options = (5, True, True, False)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True, name="desktop-signals")
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=1)

    def run(self):
        idle = cast = x11 = None
        departures = Departures()
        task_due = 0.
        task_game = ""
        task_window = None
        if os.getenv("DISPLAY") and not os.getenv("WAYLAND_DISPLAY"):
            try:
                x11 = XIdle()
            except (OSError, AttributeError):
                pass
        minutes = music_due = retry = lock_due = 0
        locked = False
        music = False
        wayland = bool(os.getenv("WAYLAND_DISPLAY") and os.getenv("XDG_RUNTIME_DIR"))
        hypr = wayland and os.getenv("HYPRLAND_INSTANCE_SIGNATURE")
        try:
            while not self.stop.is_set():
                now = time.monotonic()
                limit, listen, visible, cinema_titles = self.options
                if idle and minutes != limit:
                    idle.sock.close()
                    idle = None
                    retry = 0
                if now >= retry:
                    retry = now + 30
                    if wayland and not idle:
                        minutes = limit
                        try:
                            idle = IdleNotifications(limit)
                        except OSError:
                            pass
                    if hypr and not cast:
                        try:
                            cast = CastEvents()
                        except OSError:
                            pass
                seconds = None
                sharing = False
                if idle:
                    try:
                        seconds = idle.read()
                    except (OSError, struct.error):
                        idle.sock.close()
                        idle = None
                if cast:
                    try:
                        sharing = cast.read()
                    except OSError:
                        cast.sock.close()
                        cast = None
                if x11:
                    seconds = x11.read()
                if seconds is None:
                    seconds = idle_seconds()
                app, full, handle = focused_window(self.display, cinema_titles)
                # Scan only when the foreground window lacks a specific game
                # identity. Never treat an idle Steam library as a game.
                if app == "game" or (full and app in ("", "other")):
                    if now >= task_due or task_window != handle:
                        task_window = handle
                        task_due = now + 5
                        task_game = running_game()
                    app = task_game or app
                closed = departures.sample(app, handle, now)
                output, ws = focused_output()
                if now >= lock_due:
                    locked = session_locked()
                    lock_due = now + (0 if visible or sys.platform == "win32" else 3)
                if listen and now >= music_due and not locked and app not in GAMES:
                    music = is_music_playing()
                    music_due = now + 4
                self.snapshot = Signals(app, full, locked, seconds, listen and music, sharing, output, ws, closed,
                                        playing=departures.playing)
                self.stop.wait(.8 if visible else 2.)
        finally:
            if x11:
                x11.close()
            for source in (idle, cast):
                if source:
                    source.sock.close()


class XIdle:
    """One Xlib connection owned and closed exclusively by the sensor thread."""
    def __init__(self):
        import ctypes as c

        class Info(c.Structure):
            _fields_ = [("window",c.c_ulong), ("state",c.c_int), ("kind",c.c_int),
                        ("since",c.c_ulong), ("idle",c.c_ulong), ("mask",c.c_ulong)]
        self.info = Info()
        self.xlib = c.CDLL("libX11.so.6")
        self.xss = c.CDLL("libXss.so.1")
        self.xlib.XOpenDisplay.restype = c.c_void_p
        self.xlib.XDefaultRootWindow.restype = c.c_ulong
        self.xlib.XDefaultRootWindow.argtypes = [c.c_void_p]
        self.xlib.XCloseDisplay.argtypes = [c.c_void_p]
        self.xss.XScreenSaverQueryInfo.argtypes = [c.c_void_p, c.c_ulong, c.POINTER(Info)]
        self.display = self.xlib.XOpenDisplay(None)
        if not self.display:
            raise OSError("no X11")
        self.root = self.xlib.XDefaultRootWindow(self.display)

    def read(self):
        if self.xss.XScreenSaverQueryInfo(self.display, self.root, self.info):
            return self.info.idle/1000
        return None

    def close(self):
        self.xlib.XCloseDisplay(self.display)
