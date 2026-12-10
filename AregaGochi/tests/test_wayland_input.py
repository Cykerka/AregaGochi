"""Overlay input and clearing regressions; no compositor or real desktop needed."""

import os
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


class WaylandInputTests(unittest.TestCase):
    def setUp(self):
        from aregagochi.platform import linux_wayland as w
        try:
            w._load_modules()
        except (ImportError, ValueError, OSError) as exc:
            self.skipTest(str(exc))
        self.w = w
        monitor = mock.Mock()
        monitor.get_geometry.return_value.width = 1920
        monitor.get_geometry.return_value.height = 1080
        for name, value in (("_window", mock.Mock()), ("_area", mock.Mock()),
                            ("_monitor", monitor),
                            ("_input_signature", None), ("_pressed", set()),
                            ("_drag_capture", False), ("_image", None)):
            patch = mock.patch.object(w, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_empty_frame_does_not_capture_desktop(self):
        self.w._set_input_region(None)
        region = self.w._window.get_surface().set_input_region.call_args.args[0]
        self.assertIsNotNone(region)  # None would mean the entire window!
        self.assertTrue(region.is_empty())

    def test_occupied_tiles_keep_far_transparent_pixels_clickable(self):
        w = self.w
        data = bytearray(64 * 64 * 4)
        data[3] = 255
        w._set_input_region(data, 64, 64, (100, 200))
        region = w._window.get_surface().set_input_region.call_args.args[0]
        self.assertTrue(region.contains_point(100, 200))
        self.assertFalse(region.contains_point(130, 230))
        self.assertFalse(region.contains_point(900, 500))

    def test_press_claims_screen_for_the_gesture_then_cancel_releases(self):
        """Жест должен дожить до отпускания, даже если курсор улетел от спрайта."""
        w = self.w
        gesture = mock.Mock()
        gesture.get_current_button.return_value = 1
        with mock.patch.object(w, "_post") as post:
            w._on_pressed(gesture, 1, 110, 210)
            region = w._window.get_surface().set_input_region.call_args.args[0]
            self.assertTrue(region.contains_point(110, 210))
            self.assertTrue(region.contains_point(1700, 900))
            self.assertEqual(w.buttons_pressed(), (True, False, False))
            w._on_cancel(gesture, None)
            self.assertEqual(w.buttons_pressed(), (False, False, False))
            self.assertEqual(post.call_count, 2)

    def test_draw_replaces_old_pixels_with_transparency(self):
        w = self.w
        target = w._cairo.ImageSurface(w._cairo.FORMAT_ARGB32, 32, 32)
        cr = w._cairo.Context(target)
        cr.set_source_rgb(0, 0, 1)
        cr.paint()
        w._draw(None, cr, 32, 32, None)
        target.flush()
        self.assertFalse(any(target.get_data()))
        w._image = w._cairo.ImageSurface(w._cairo.FORMAT_ARGB32, 2, 2)
        paint = w._cairo.Context(w._image)
        paint.set_source_rgb(1, 0, 0)
        paint.paint()
        with mock.patch.object(w, "_image_origin", (5, 7)):
            w._draw(None, cr, 32, 32, None)
        target.flush()
        self.assertEqual(bytes(target.get_data())[(7 * 32 + 5) * 4 + 3], 255)
        w._image = None
        w._draw(None, cr, 32, 32, None)
        target.flush()
        self.assertFalse(any(target.get_data()))


class CroppedFrameTests(unittest.TestCase):
    def test_visible_bounds_ignore_opaque_black_and_preserve_edge_pixels(self):
        import pygame
        from aregagochi.platform.overlay_frame import visible_bounds
        from aregagochi.platform.linux_x11 import frame_to_bgra
        surface = pygame.Surface((200, 120), pygame.SRCALPHA)
        surface.fill((0, 0, 0, 255))
        self.assertFalse(visible_bounds(surface))
        surface.set_at((70, 80), (255, 0, 0, 255))
        surface.set_at((82, 95), (0, 255, 0, 255))
        bounds = visible_bounds(surface)
        self.assertEqual(tuple(bounds), (70, 80, 13, 16))
        data = frame_to_bgra(surface.subsurface(bounds))
        self.assertEqual(data[:4], bytes((0, 0, 255, 255)))
        self.assertEqual(data[-4:], bytes((0, 255, 0, 255)))


class X11InputTests(unittest.TestCase):
    def test_native_press_and_pointer_snapshot_produce_only_one_press(self):
        import ctypes
        import pygame
        from aregagochi.platform import linux_x11 as w
        x11, xext = mock.Mock(), mock.Mock()
        x11.XPending.side_effect = [1, 0]
        x11.XCreateImage.return_value = 300
        x11.XCreateBitmapFromData.return_value = 400

        def native_press(_display, event):
            pointer = ctypes.cast(event, ctypes.POINTER(w.XPointerEvent)).contents
            pointer.type, pointer.button = w.BUTTON_PRESS, 1
            pointer.x, pointer.y = 11, 17

        x11.XNextEvent.side_effect = native_press
        surface = pygame.Surface((32, 32))
        surface.fill((0, 0, 0))
        surface.set_at((11, 17), (255, 0, 0))
        with mock.patch.multiple(w, _dpy=100, _win=200, _last_error=None,
                                 _last_state=0, _last_pos=(11, 17), _paint_bounds=None,
                                 _x11=x11, _xext=xext, _buttons={1: False, 2: False, 3: False}), \
             mock.patch.object(w, "_query_pointer", return_value=((11, 17), w.BUTTON1_MASK)), \
             mock.patch.object(w, "_post") as post:
            w.pump_frame(surface)
            post.assert_called_once_with(pygame, pygame.MOUSEBUTTONDOWN, (11, 17), 1)
        args = x11.XPutImage.call_args.args
        self.assertEqual(args[-4:], (11, 17, 1, 1))
