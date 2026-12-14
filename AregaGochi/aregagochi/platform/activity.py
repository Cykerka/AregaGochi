"""Desktop sensors on a worker. All I/O is local and bounded."""
import os
import socket
import struct
import sys
import threading
import time
from pathlib import Path

from aregagochi.core.context import Signals
from aregagochi.platform.focus import active_app
from aregagochi.platform.life import idle_seconds, session_locked
from aregagochi.platform.music import is_music_playing
from aregagochi.platform.workspaces import focused_output


class IdleNotifications:
    """Separate read-only Wayland client. Bind seat v1 and ext-idle-notify v1.

    No input device is requested. Two timeout objects send only idled/resumed.
    Object IDs 1 display, 2 registry, 3 seat, 4 notifier, 5/6 notifications.
    """
    def __init__(self, minutes):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(.3)
        self.buffer = bytearray()
        self.bound = set()
        self.thresholds = {5: min(120, minutes * 30), 6: minutes * 60}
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
            target = {b"wl_seat": 3, b"ext_idle_notifier_v1": 4}.get(interface)
            if target and target not in self.bound:
                self.send(2, 0, struct.pack("=II", name, length) + interface.ljust((length+3)&~3, b"\0")
                          + struct.pack("=II", 1, target))
                self.bound.add(target)
                if len(self.bound) == 2:
                    for item, threshold in self.thresholds.items():
                        self.send(4, 1, struct.pack("=III", item, int(threshold*1000), 3))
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
        self.options = (5, True, True)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True, name="desktop-signals")
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=1)

    def run(self):
        idle = cast = None
        minutes = music_due = retry = 0
        music = False
        wayland = bool(os.getenv("WAYLAND_DISPLAY") and os.getenv("XDG_RUNTIME_DIR"))
        hypr = wayland and os.getenv("HYPRLAND_INSTANCE_SIGNATURE")
        try:
            while not self.stop.is_set():
                now = time.monotonic()
                limit, listen, visible = self.options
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
                if seconds is None:
                    seconds = idle_seconds()
                app, full = active_app(self.display)
                output, ws = focused_output()
                locked = session_locked()
                if listen and now >= music_due and not locked and app != "game":
                    music = is_music_playing()
                    music_due = now + 4
                self.snapshot = Signals(app, full, locked, seconds, listen and music, sharing, output, ws)
                self.stop.wait(.8 if visible else 2.)
        finally:
            for source in (idle, cast):
                if source:
                    source.sock.close()
