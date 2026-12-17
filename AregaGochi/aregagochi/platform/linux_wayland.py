"""Native Wayland desktop layer using GTK4 + gtk4-layer-shell (wlroots protocol).

This backend is optional. X11/XWayland remains the fallback on systems without
GTK4 layer-shell. Wayland intentionally has no universal always-on-top window
API, so this layer backend works with compositors that implement wlr-layer-shell.
"""

from __future__ import annotations

import os
import sys
import time as _time

_frame_area = _gtk = _gdk = _glib = _layer = _cairo = _np = None
_window = _area = _display = _monitor = None
_context = None
_pressed: set[int] = set()
_last_pos = (0, 0)
_drag_capture = False
_closed = False
_error: str | None = None
_pixel_buffer = None
_image = None
_css_provider = None
_image_origin = (0, 0)
_input_signature = None


class OverlayError(RuntimeError):
    pass


def _load_modules() -> None:
    global _frame_area, _gtk, _gdk, _glib, _layer, _cairo, _np
    if _gtk is not None:
        return
    # PyGObject is installed by most distributions outside the project venv.
    # Add only the interpreter-matched system package directory; this backend
    # is optional and never makes X11/windowed launch depend on GI.
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    for base in ("/usr/lib", "/usr/lib64", "/usr/lib/python3/dist-packages"):
        candidate = base if base.endswith("dist-packages") else os.path.join(base, f"python{version}", "site-packages")
        if os.path.isdir(candidate) and candidate not in sys.path:
            sys.path.append(candidate)
    # Already rasterized on the CPU. Avoid a second GPU context, swapchain
    # and Vulkan remap churn for each visit. This override is local to the pet process.
    os.environ["GSK_RENDERER"] = os.getenv("AREGAGOCHI_RENDERER", "cairo")
    import gi
    gi.require_foreign("cairo")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell
    gi.require_version("Graphene", "1.0")
    from gi.repository import Graphene
    import cairo
    import numpy

    class FrameArea(Gtk.DrawingArea):
        def do_snapshot(self, snapshot):
            # GTK compares successive render nodes, including removal on exit.
            # Keep the layer full-size for gestures but rasterize only the crop.
            if _image is None:
                return
            bounds = Graphene.Rect()
            bounds.init(*_image_origin, _image.get_width(), _image.get_height())
            cr = snapshot.append_cairo(bounds)
            cr.set_source_surface(_image, *_image_origin)
            cr.paint()

    _frame_area = FrameArea
    _gtk, _gdk, _glib, _layer = Gtk, Gdk, GLib, Gtk4LayerShell
    _cairo, _np = cairo, numpy


def available() -> bool:
    """True when this is a Wayland session and the optional layer-shell stack exists."""
    if not os.environ.get("WAYLAND_DISPLAY"):
        return False
    try:
        _load_modules()
        return True
    except (ImportError, ValueError, OSError):
        return False


def open_overlay() -> tuple[int, int]:
    """Create a transparent, top-layer surface before pygame initializes."""
    global _window, _area, _display, _monitor, _context, _closed, _error, _css_provider
    if not available():
        raise OverlayError("GTK4 layer-shell недоступен в этой Wayland-сессии")
    _gtk.init()
    _display = _gdk.Display.get_default()
    if _display is None:
        raise OverlayError("GTK не подключился к Wayland display")
    if not _layer.is_supported():
        raise OverlayError("композитор не поддерживает Wayland layer-shell")
    monitors = _display.get_monitors()
    _monitor = monitors.get_item(0) if monitors.get_n_items() else None
    if _monitor is None:
        raise OverlayError("Wayland не сообщил монитор для оверлея")
    geometry = _monitor.get_geometry()
    width, height = int(geometry.width), int(geometry.height)

    _window = _gtk.Window()
    _window.set_title("AregaGochi")
    _window.set_decorated(False)
    _window.set_resizable(False)
    _window.set_default_size(width, height)
    _area = _frame_area()
    _area.set_content_width(width)
    _area.set_content_height(height)
    _window.set_child(_area)
    _css_provider = _gtk.CssProvider()
    _css_provider.load_from_data(
        b"window, drawingarea { background-color: transparent; background-image: none; }"
    )
    _gtk.StyleContext.add_provider_for_display(
        _display, _css_provider, _gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    _layer.init_for_window(_window)
    _layer.set_namespace(_window, "aregagochi")
    _layer.set_layer(_window, _layer.Layer.OVERLAY)
    _layer.set_monitor(_window, _monitor)
    for edge in (_layer.Edge.TOP, _layer.Edge.BOTTOM, _layer.Edge.LEFT, _layer.Edge.RIGHT):
        _layer.set_anchor(_window, edge, True)
    _layer.set_exclusive_zone(_window, -1)
    _layer.set_keyboard_mode(_window, _layer.KeyboardMode.NONE)

    click = _gtk.GestureClick()
    click.set_button(0)
    click.connect("pressed", _on_pressed)
    click.connect("released", _on_released)
    click.connect("cancel", _on_cancel)
    _area.add_controller(click)
    motion = _gtk.EventControllerMotion()
    motion.connect("motion", _on_motion)
    motion.connect("leave", _on_leave)
    _area.add_controller(motion)
    flags = _gtk.EventControllerScrollFlags
    scroll = _gtk.EventControllerScroll.new(flags.VERTICAL | flags.DISCRETE)
    scroll.connect("scroll", _on_scroll)
    _area.add_controller(scroll)
    _window.connect("close-request", _on_close)
    # Install an EMPTY region before the first map/commit, including startup silence.
    _window.realize()
    _window.get_surface().set_input_region(_cairo.Region())
    # Map only when the first painted frame is ready.

    _context = _glib.MainContext.default()
    if _window.get_surface() is None:
        close_overlay()
        raise OverlayError("композитор не создал Wayland layer surface")
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    _closed, _error = False, None
    return width, height


def _post(event_type: int, pos: tuple[int, int], button: int | None = None) -> None:
    try:
        import pygame
        attrs = {"pos": (int(pos[0]), int(pos[1])), "timestamp": _time.monotonic()}
        if button is not None:
            attrs["button"] = button
        pygame.event.post(pygame.event.Event(event_type, **attrs))
    except Exception:
        pass


def _claim_whole_screen() -> None:
    """На время жеста отдать оверлею весь экран, чтобы не потерять курсор."""
    global _input_signature
    if _window is None or _window.get_surface() is None:
        return
    geometry = _monitor.get_geometry()
    region = _cairo.Region(_cairo.RectangleInt(0, 0, int(geometry.width), int(geometry.height)))
    _window.get_surface().set_input_region(region)
    _input_signature = ("full", int(geometry.width), int(geometry.height))


def _on_pressed(gesture, _count, x, y) -> None:
    global _last_pos, _drag_capture
    import pygame
    button = int(gesture.get_current_button())
    _last_pos = (int(x), int(y))
    _pressed.add(button)
    _drag_capture = True
    # Wayland/GTK keeps the button sequence until release. Expanding the input
    # region here is not a global pointer grab: it lasts only while the button
    # is held, so a fast throw cannot cancel the gesture mid-flight.
    gesture.set_state(_gtk.EventSequenceState.CLAIMED)
    _claim_whole_screen()
    _post(pygame.MOUSEBUTTONDOWN, _last_pos, button)


def _on_released(gesture, _count, x, y) -> None:
    global _last_pos, _drag_capture
    import pygame
    button = int(gesture.get_current_button())
    _last_pos = (int(x), int(y))
    _pressed.discard(button)
    _post(pygame.MOUSEBUTTONUP, _last_pos, button)
    _drag_capture = bool(_pressed)


def _on_cancel(_gesture, _sequence) -> None:
    global _drag_capture
    import pygame
    for button in tuple(_pressed):
        _post(pygame.MOUSEBUTTONUP, _last_pos, button)
    _pressed.clear()
    _drag_capture = False


def _on_scroll(_controller, _dx, dy):
    import pygame
    if _drag_capture or not dy:
        return False
    for _ in range(min(4, abs(int(dy)))):
        _post(pygame.MOUSEBUTTONDOWN, _last_pos, 4 if dy < 0 else 5)
    return True


def _on_leave(*_args):
    global _last_pos
    if not _drag_capture:
        _last_pos = (-10000, -10000)


def _on_motion(_controller, x, y) -> None:
    global _last_pos
    import pygame
    pos = (int(x), int(y))
    rel = (pos[0] - _last_pos[0], pos[1] - _last_pos[1])
    _last_pos = pos
    buttons = tuple(i in _pressed for i in (1, 2, 3))
    try:
        pygame.event.post(pygame.event.Event(
            pygame.MOUSEMOTION, pos=pos, rel=rel, buttons=buttons,
            timestamp=_time.monotonic(),
        ))
    except Exception:
        pass


def _on_close(_window):
    global _closed
    _closed = True
    return True


def _set_input_region(data: bytes | None, width=0, height=0, origin=(0, 0)) -> None:
    """Bound input to occupied 8px tiles in the cropped frame; None means EMPTY."""
    global _input_signature
    if _window is None or _window.get_surface() is None:
        return
    region = _cairo.Region()
    signature = (0,)
    if data is not None and width and height:
        alpha = _np.frombuffer(data, dtype=_np.uint8).reshape(height, width, 4)[:, :, 3]
        rows, cols = (height + 7) // 8, (width + 7) // 8
        padded = _np.zeros((rows * 8, cols * 8), dtype=_np.uint8)
        padded[:height, :width] = alpha
        # Every uint64 spans eight alpha bytes. Only zero/nonzero matters.
        occupied = padded.view(_np.uint64).reshape(rows, 8, cols).any(axis=1)
        signature = (origin, width, height, occupied.tobytes())
        if signature == _input_signature:
            return
        ox, oy = origin
        # One transition pass for the entire crop. Each row starts and ends empty.
        bordered = _np.zeros((rows, cols + 2), dtype=bool)
        bordered[:, 1:-1] = occupied
        yy, xx = _np.nonzero(bordered[:, 1:] != bordered[:, :-1])
        for y, left, right in zip(yy[::2].tolist(), xx[::2].tolist(), xx[1::2].tolist()):
            x, end = left * 8, min(width, right * 8)
            region.union(_cairo.Region(_cairo.RectangleInt(
                ox + x, oy + y * 8, end - x, min(8, height - y * 8)
            )))
    elif signature == _input_signature:
        return
    _window.get_surface().set_input_region(region)
    _input_signature = signature


def _unmap():
    """An empty GTK render tree can skip wl_surface.commit entirely.

    Remove the layer itself, including its input region. A queue_draw() on an
    empty snapshot alone leaves the compositor showing the last nonempty crop.
    """
    global _pixel_buffer, _image, _input_signature, _last_pos, _drag_capture
    _image = _pixel_buffer = None
    _input_signature = None
    _pressed.clear()
    _drag_capture = False
    _last_pos = (-10000, -10000)
    if _window.get_visible():
        _window.set_visible(False)
        _display.flush()


def pump_frame(surface, full_input: bool = False) -> None:
    """Present the latest pygame frame and dispatch Wayland input.

    full_input включается, пока Арыга тащат мышью: иначе быстрый бросок
    выносит курсор за пределы силуэта, GTK отменяет жест, и сцена видит
    отпускание раньше времени — сильный бросок превращается в падение.
    """
    global _pixel_buffer, _image, _error, _image_origin, _input_signature
    if _closed:
        _error = "окно слоя закрыто оконным менеджером"
        return
    try:
        from aregagochi.platform.linux_x11 import frame_buffer
        from aregagochi.platform.overlay_frame import visible_bounds
        bounds = visible_bounds(surface)
        if not bounds and not full_input:
            _unmap()
            pump_idle()
            return
        if not _window.get_visible():
            _window.realize()
            _window.get_surface().set_input_region(_cairo.Region())
            _input_signature = None
            _window.present()
        if bounds.width and bounds.height:
            data = _pixel_buffer = frame_buffer(surface.subsurface(bounds))
            _image_origin = bounds.topleft
            _image = _cairo.ImageSurface.create_for_data(
                _pixel_buffer, _cairo.FORMAT_ARGB32, bounds.width, bounds.height, bounds.width * 4
            )
        else:
            _image = _pixel_buffer = None
        if full_input and _window is not None and _window.get_surface() is not None:
            # Пока кнопка зажата, весь экран принимает движение: так жест
            # не обрывается, даже если курсор ушёл далеко от спрайта.
            region = _cairo.Region(_cairo.RectangleInt(
                0, 0, surface.get_width(), surface.get_height()
            ))
            signature = ("full", surface.get_width(), surface.get_height())
            if signature != _input_signature:
                _window.get_surface().set_input_region(region)
                _input_signature = signature
        elif bounds.width and bounds.height:
            _set_input_region(data, bounds.width, bounds.height, bounds.topleft)
        else:
            _set_input_region(None)
        _area.queue_draw()
        pump_idle()
    except Exception as exc:
        _error = f"Wayland layer-shell: {exc}"


def close_overlay() -> None:
    global _window, _area, _display, _monitor, _context, _image, _pixel_buffer, _css_provider
    global _input_signature, _drag_capture
    if _window is not None:
        _window.destroy()
    _window = _area = _display = _monitor = _context = _image = _pixel_buffer = _css_provider = None
    _input_signature = None
    _pressed.clear()
    _drag_capture = False


def pointer_pos() -> tuple[int, int]:
    return _last_pos


def buttons_pressed() -> tuple[bool, bool, bool]:
    return tuple(i in _pressed for i in (1, 2, 3))


def overlay_error() -> str | None:
    return _error


def get_work_area() -> tuple[int, int, int, int]:
    geometry = _monitor.get_geometry()
    return 0, 0, int(geometry.width), int(geometry.height)


def get_window_pos() -> tuple[int, int]:
    return 0, 0


def apply_desktop_window(*_args, **_kwargs) -> None:
    return None


def set_always_on_top(_enabled: bool) -> None:
    return None


def make_dpi_aware() -> None:
    return None


def follow_output(name):
    global _monitor
    monitors = _display.get_monitors()
    count = monitors.get_n_items()
    selected = next((m for m in (monitors.get_item(i) for i in range(count))
                     if m.get_connector() == name), None)
    if selected is None:
        selected = _monitor if _monitor.is_valid() else (monitors.get_item(0) if count else None)
    if selected is None:
        return None
    rect = selected.get_geometry()
    if selected == _monitor and (_area.get_content_width(), _area.get_content_height()) == (rect.width, rect.height):
        return None
    _unmap()
    _monitor = selected
    geometry = _monitor.get_geometry()
    width, height = geometry.width, geometry.height
    _area.set_content_width(width)
    _area.set_content_height(height)
    _window.set_default_size(width, height)
    _layer.set_monitor(_window, _monitor)
    return width, height


def pump_idle():
    for _ in range(32):
        if not _context.pending():
            break
        _context.iteration(False)
