"""Play one click-through rehearsal on the current Wayland output at 60 Hz."""

import argparse
import os
import random
import sys
import tempfile
import time
from collections import Counter
from ctypes.util import find_library
from pathlib import Path
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", nargs="?", default="043")
    args = parser.parse_args()
    library = find_library("gtk4-layer-shell")
    preload = os.getenv("LD_PRELOAD", "")
    if not library or not os.getenv("WAYLAND_DISPLAY"):
        parser.error("Wayland and gtk4-layer-shell required")
    if library not in preload.split():
        os.execve(sys.executable, [sys.executable, *sys.argv],
                  dict(os.environ, LD_PRELOAD=f"{library} {preload}".strip()))
    os.environ["GDK_BACKEND"] = "wayland"
    with tempfile.TemporaryDirectory() as directory:
        os.environ["XDG_DATA_HOME"] = directory
        from rehearse import DesktopScene, VisitPlayer, NAMES, pygame
        from aregagochi.platform import linux_wayland as backend
        if args.scene not in NAMES:
            parser.error("Unknown scene")
        random.seed(9)
        size = backend.open_overlay()
        try:
            pygame.init()
            surface = pygame.display.set_mode(size)
            scene = DesktopScene(save_dir=Path(directory))
            scene._mouse_pos = lambda: (-100, -100)
            scene.set_pixel_k(3)
            player = VisitPlayer(scene, 14)
            player.director.rng.seed(5)
            player.director.start(args.scene, 14)
            # Keep the real window's initial empty input region. Build the
            # usual tile mask but discard it before it reaches the compositor.
            with patch.object(backend, "_window", DummyWindow(backend._window)):
                measure(backend, player, surface)
        finally:
            backend.close_overlay()
            pygame.quit()


class DummyWindow:
    def __init__(self, window):
        self.window = window

    def __getattr__(self, name):
        return getattr(self.window, name)

    def get_surface(self):
        return self

    def set_input_region(self, region):
        pass


def measure(backend, player, surface):
    totals = Counter()
    dispatch = backend.pump_idle
    clock = time.thread_time_ns

    def timed_dispatch():
        start = clock()
        dispatch()
        totals["gtk"] += clock() - start

    frames = round(sum(span for _, span in player.director.beats) * 60)
    start = time.monotonic()
    cpu = time.process_time()
    with patch.object(backend, "pump_idle", timed_dispatch):
        for i in range(frames):
            before = clock()
            player.update(1 / 60)
            updated = clock()
            player.draw(surface)
            drawn = clock()
            backend.pump_frame(surface)
            presented = clock()
            if backend.overlay_error():
                raise RuntimeError(backend.overlay_error())
            totals["update"] += updated - before
            totals["draw"] += drawn - updated
            totals["present"] += presented - drawn
            time.sleep(max(0, (i + 1) / 60 - (time.monotonic() - start)))
    elapsed = time.monotonic() - start
    totals["present"] -= totals["gtk"]
    print(surface.get_size(), frames, f"frames, {frames / elapsed:.1f} FPS,"
          f" {(time.process_time() - cpu) / elapsed:.1%} process CPU")
    for key, value in totals.items():
        print(f"{key}: {value / frames / 1e6:.3f} ms/frame (main thread CPU)")


if __name__ == "__main__":
    main()
