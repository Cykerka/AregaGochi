"""Exercise real overlay transitions. Run ONLY on a private, idle test display.

Wayland requires grim and GTK layer shell. Pass two output names to exercise
monitor migration. X11 reads back the overlay's own ARGB window using XGetImage.
No screenshot is saved. Use a static background and disable compositor effects.
"""
import argparse
import ctypes as c
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def x_pixels(backend, size):
    api = backend._x11
    api.XGetImage.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint,
                              c.c_uint, c.c_ulong, c.c_int]
    api.XGetImage.restype = c.c_void_p
    api.XDestroyImage.argtypes = [c.c_void_p]

    class Image(c.Structure):
        _fields_ = [('header', c.c_int * 4), ('data', c.c_void_p)]

    ptr = api.XGetImage(backend._dpy, backend._win, 0, 0, *size, 0xffffffff, 2)
    if not ptr:
        raise RuntimeError('XGetImage failed')
    try:
        return c.string_at(Image.from_address(ptr).data, size[0] * size[1] * 4)
    finally:
        api.XDestroyImage(ptr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backend', choices=['wayland', 'x11'])
    parser.add_argument('--outputs', nargs='+')
    parser.add_argument('--cycles', type=int, default=6)
    args = parser.parse_args()
    wayland = args.backend == 'wayland'
    if wayland and not args.outputs:
        parser.error('Specify isolated --outputs')
    if wayland and 'gtk4-layer-shell' not in os.getenv('LD_PRELOAD', ''):
        from ctypes.util import find_library
        os.execve(sys.executable, [sys.executable, *sys.argv],
                  dict(os.environ, LD_PRELOAD=find_library('gtk4-layer-shell'), GDK_BACKEND='wayland'))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['XDG_DATA_HOME'] = tmp
        from rehearse import DesktopScene, VisitPlayer, pygame
        from aregagochi.core.conductor import Conductor
        from aregagochi.core.control import Store
        if wayland:
            from aregagochi.platform import linux_wayland as backend
        else:
            from aregagochi.platform import linux_x11 as backend
        size = backend.open_overlay()
        pygame.init()
        store = Store(':memory:')
        try:
            dst = pygame.display.set_mode(size)
            s = DesktopScene(save_dir=Path(tmp))
            s._mouse_pos = lambda: (-100, -100)
            p = VisitPlayer(s, 14)
            ctrl = Conductor(p, store)
            p.director.rng.seed(9)
            outputs = args.outputs if wayland else ['X11']

            def snapshot(output):
                if not wayland:
                    return x_pixels(backend, dst.get_size())
                return subprocess.check_output(['grim', '-o', output, '-t', 'ppm', '-'])

            def present():
                p.draw(dst)
                backend.pump_frame(dst)
                if backend.overlay_error():
                    raise RuntimeError(backend.overlay_error())

            def settle():
                if wayland:
                    for _ in range(14):
                        backend.pump_idle()
                        time.sleep(.01)

            empty = {out: snapshot(out) for out in outputs}
            start = time.monotonic()
            cpu = time.process_time()
            for i in range(args.cycles):
                ctrl.cancel()
                out = outputs[i % len(outputs)]
                key = ('resolve', '045', 'browser', '159', 'files', 'sax')[i % 6]
                p.director.start(key, 14)
                p.update(.01)
                p.update(2.)
                p.update(.6)
                present()
                if wayland:
                    size = backend.follow_output(out)
                    if size:
                        dst = pygame.display.set_mode(size)
                        p.home = dst.get_width() // 2
                        p.update(.02)
                        present()
                settle()
                if snapshot(out) == empty[out]:
                    raise AssertionError((i, 'missing scene', key, out))
                if i % 3 == 0:
                    while p.director.kind:
                        p.update(p.director.beats[p.director.index][1])
                        present()
                else:
                    ctrl.cancel()
                    if i % 3 == 2:
                        p.director.start('043', 14)
                        p.update(.7)
                        present()
                        settle()
                        ctrl.cancel()
                    present()
                settle()
                for name in outputs:
                    if snapshot(name) != empty[name]:
                        raise AssertionError((i, 'stale pixels', name, key))
                if i % 25 == 0 or i + 1 == args.cycles:
                    rss = int(Path('/proc/self/statm').read_text().split()[1]) * os.sysconf('SC_PAGE_SIZE')
                    print(args.backend, i+1, 'cycles, MiB', round(rss/2**20, 1),
                          'elapsed', round(time.monotonic()-start, 1), 'CPU s', round(time.process_time()-cpu, 2), flush=True)
        finally:
            store.db.close()
            backend.close_overlay()
            pygame.quit()


if __name__ == '__main__':
    main()
