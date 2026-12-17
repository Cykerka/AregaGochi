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

    def test_empty_frame_unmaps_then_reestablishes_same_input_on_return(self):
        import pygame
        w = self.w
        surface = pygame.Surface((33, 22))
        surface.set_at((32, 21), "red")
        window = w._window
        with mock.patch.multiple(w, _display=mock.Mock(), _error=None, _closed=False,
                                 _pixel_buffer=None, _image_origin=(0, 0), _last_pos=(0, 0)), \
                mock.patch.object(w, "pump_idle"):
            window.get_visible.return_value = True
            w.pump_frame(surface)
            self.assertIsNotNone(w._image)
            surface.fill(0)
            w.pump_frame(surface)
            window.set_visible.assert_called_once_with(False)
            w._display.flush.assert_called_once()
            self.assertIsNone(w._image)
            self.assertIsNone(w._pixel_buffer)
            window.get_visible.return_value = False
            surface.set_at((32, 21), "red")
            w.pump_frame(surface)
            window.present.assert_called_once()
            self.assertIsNone(w.overlay_error())
            regions = window.get_surface().set_input_region.call_args_list
            self.assertTrue(regions[-2].args[0].is_empty())
            self.assertTrue(regions[-1].args[0].contains_point(32, 21))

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

    def test_odd_crop_sparse_runs_and_no_redundant_input_update(self):
        w=self.w
        width,height=35,19
        data=bytearray(width*height*4)
        points=[(0,0),(18,5),(34,0),(10,10),(32,18)]
        for x,y in points:
            data[(y*width+x)*4+3]=255
        for _ in range(2):
            w._set_input_region(data,width,height,(9,17))
        setter=w._window.get_surface().set_input_region
        setter.assert_called_once()
        region=setter.call_args.args[0]
        tiles={(x//8,y//8) for x,y in points}
        for y in range(height+1):
            for x in range(width+1):
                expected=x<width and y<height and (x//8,y//8) in tiles
                self.assertEqual(region.contains_point(9+x,17+y),expected)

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

    def test_snapshot_moves_crop_and_drops_node_on_empty_frame(self):
        w = self.w
        w._image = w._cairo.ImageSurface(w._cairo.FORMAT_ARGB32, 2, 3)
        paint = w._cairo.Context(w._image)
        paint.set_source_rgb(1, 0, 0)
        paint.paint()
        for x, y in [(5, 7), (18, 0)]:
            snapshot = mock.Mock()
            target = w._cairo.ImageSurface(w._cairo.FORMAT_ARGB32, 32, 32)
            snapshot.append_cairo.return_value = w._cairo.Context(target)
            with mock.patch.object(w, "_image_origin", (x, y)):
                w._frame_area.do_snapshot(None, snapshot)
            bounds, = snapshot.append_cairo.call_args.args
            self.assertEqual((bounds.get_x(), bounds.get_y(), bounds.get_width(),
                              bounds.get_height()), (x, y, 2, 3))
            target.flush()
            alpha = bytes(target.get_data())[3::4]
            self.assertEqual(alpha.count(255), 6)
            self.assertEqual(alpha[y * 32 + x], 255)
        w._image = None
        snapshot = mock.Mock()
        w._frame_area.do_snapshot(None, snapshot)
        snapshot.append_cairo.assert_not_called()


class CroppedFrameTests(unittest.TestCase):
    def test_native_and_swapped_frames_have_identical_bgra(self):
        import pygame
        from aregagochi.platform.linux_x11 import frame_buffer
        for masks in [(0xff0000,0xff00,0xff,0xff000000),(0xff,0xff00,0xff0000,0xff000000)]:
            parent=pygame.Surface((99,55),pygame.SRCALPHA,32,masks)
            parent.fill((0,0,0,255))
            crop=parent.subsurface((24,21,32,13))
            crop.set_at((31,12),(129,65,13,0))
            crop.set_at((0,0),(1,2,3,12))
            data=frame_buffer(crop)
            self.assertEqual(data[:4],bytes([3,2,1,255]))
            self.assertEqual(data[-4:],bytes([13,65,129,255]))
            self.assertFalse(any(data[4:-4]))
            self.assertFalse(crop.get_locked())
            self.assertEqual(crop.get_at((31,12)).a,0)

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
        x11.XPending.side_effect = [1, 0, 0]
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
            # X11 ShapeInput is 2. ShapeClip (1) would clip the next paint and clear.
            self.assertEqual(xext.XShapeCombineMask.call_args.args[2], 2)
            surface.fill(0)
            w.pump_frame(surface)
            x11.XClearArea.assert_called_once_with(100, 200, 11, 17, 1, 1, 0)
            self.assertEqual(xext.XShapeCombineRectangles.call_args.args[2:7], (2, 0, 0, None, 0))
            self.assertIsNone(w._paint_bounds)
            self.assertIsNone(w._buffer)
        args = x11.XPutImage.call_args.args
        self.assertEqual(args[-4:], (11, 17, 1, 1))
