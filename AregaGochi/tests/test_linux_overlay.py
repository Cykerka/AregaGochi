"""Linux-оверлей (platform/linux_x11.py): конвертеры кадров и масок без X-сервера.

Сам X-оверлей без дисплея не проверишь — его тестируют на живой машине
(README, раздел «Linux»). Здесь проверяется математика, которая должна быть
верной ещё до подключения к X: ключ прозрачности, битовую маску и
переключение платформенного слоя в зависимости от окружения.
"""

import os
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


@unittest.skipUnless(os.environ.get("SDL_VIDEODRIVER") == "dummy", "нужен pygame")
class FrameConvertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pygame

        pygame.init()
        pygame.display.set_mode((8, 4))

    @classmethod
    def tearDownClass(cls):
        import pygame

        pygame.quit()

    def test_black_becomes_transparent_and_color_stays(self):
        from aregagochi.platform import linux_x11

        surface = __import__("pygame").display.get_surface()
        surface.fill((0, 0, 0))
        surface.set_at((1, 1), (255, 0, 0))     # красный
        surface.set_at((2, 1), (0, 255, 0))     # зелёный (проверка порядка байтов)

        bgra = linux_x11.frame_to_bgra(surface)
        self.assertEqual(len(bgra), 8 * 4 * 4)

        def px(x, y):
            off = (y * 8 + x) * 4
            return tuple(bgra[off:off + 4])

        self.assertEqual(px(0, 0), (0, 0, 0, 0))          # чёрный → альфа 0
        self.assertEqual(px(1, 1), (0, 0, 255, 255))      # красный: B,G,R,A
        self.assertEqual(px(2, 1), (0, 255, 0, 255))      # зелёный

    def test_mask_bits_lsb_first_with_stride(self):
        from aregagochi.platform import linux_x11

        alpha = bytearray(2 * 10)
        alpha[0] = 255
        alpha[10 + 9] = 255
        bits = linux_x11.mask_bytes(bytes(alpha), 10, 2)
        self.assertEqual(bits, bytes([0b00000001, 0, 0, 0b00000010]))
        self.assertEqual(
            linux_x11.mask_bytes(bytes(alpha), 10, 2, stride=4),
            bytes([0b00000001, 0, 0, 0, 0, 0b00000010, 0, 0]),
        )

    def test_new_frame_releases_previous_buffer_without_cyclic_gc(self):
        import gc
        import weakref
        import pygame
        from aregagochi.platform import linux_x11 as overlay

        surface=pygame.Surface((96,48))
        surface.fill((24,35,66))
        with (
            mock.patch.multiple(overlay,_win=2,_dpy=3,_x11=mock.Mock(),_xext=mock.Mock(),
                                _last_error=None,_buffer=None,_mask_bits=None,_paint_bounds=None),
            mock.patch.object(overlay,"_drain_events"),
            mock.patch.object(overlay,"_query_pointer",return_value=(None,0)),
        ):
            previous=gc.isenabled()
            gc.disable()
            try:
                overlay.pump_frame(surface)
                old=weakref.ref(overlay._buffer)
                mask=weakref.ref(overlay._mask_bits)
                overlay.pump_frame(surface)
                self.assertIsNone(old())
                self.assertIsNone(mask())
            finally:
                if previous:
                    gc.enable()

    def test_pointer_snapshot_posts_release_for_unchanged_cursor(self):
        from aregagochi.platform import linux_x11
        import pygame

        event_poster = mock.Mock()
        with (
            mock.patch.object(linux_x11, "_dpy", 100),
            mock.patch.object(linux_x11, "_win", 200),
            mock.patch.object(linux_x11, "_last_error", None),
            mock.patch.object(linux_x11, "_last_pos", (120, 240)),
            mock.patch.object(linux_x11, "_last_state", 1 << 8),
            mock.patch.object(linux_x11, "_drain_events"),
            mock.patch.object(linux_x11, "_query_pointer", return_value=((120, 240), 0)),
            mock.patch.object(linux_x11, "frame_to_bgra", return_value=bytes((12, 34, 56, 255))),
            mock.patch.object(linux_x11, "mask_bytes", return_value=b"\x01"),
            mock.patch.object(linux_x11, "create_string_buffer", side_effect=lambda data: data),
            mock.patch.object(linux_x11, "_buffer", None),
            mock.patch.object(linux_x11, "_mask_bits", b"\x01"),
            mock.patch.object(linux_x11, "_x11") as x11,
            mock.patch.object(linux_x11, "_xext"),
            mock.patch.object(pygame.event, "post", event_poster),
        ):
            x11.XCreateImage.return_value = 300
            x11.XCreateBitmapFromData.return_value = 400
            linux_x11.pump_frame(pygame.Surface((1, 1)))
        posted = [call.args[0] for call in event_poster.call_args_list]
        self.assertTrue(any(e.type == pygame.MOUSEBUTTONUP and e.button == 1 for e in posted))

    def test_pointer_snapshot_posts_press_while_cursor_moves(self):
        from aregagochi.platform import linux_x11
        import pygame

        event_poster = mock.Mock()
        with (
            mock.patch.object(linux_x11, "_dpy", 100),
            mock.patch.object(linux_x11, "_win", 200),
            mock.patch.object(linux_x11, "_last_error", None),
            mock.patch.object(linux_x11, "_last_pos", (110, 240)),
            mock.patch.object(linux_x11, "_paint_bounds", (120, 240, 1, 1)),
            mock.patch.object(linux_x11, "_last_state", 0),
            mock.patch.object(linux_x11, "_drain_events"),
            mock.patch.object(linux_x11, "_query_pointer", return_value=((120, 240), 1 << 8)),
            mock.patch.object(linux_x11, "frame_to_bgra", return_value=bytes((12, 34, 56, 255))),
            mock.patch.object(linux_x11, "mask_bytes", return_value=b"\x01"),
            mock.patch.object(linux_x11, "create_string_buffer", side_effect=lambda data: data),
            mock.patch.object(linux_x11, "_buffer", None),
            mock.patch.object(linux_x11, "_mask_bits", b"\x01"),
            mock.patch.object(linux_x11, "_x11") as x11,
            mock.patch.object(linux_x11, "_xext"),
            mock.patch.object(pygame.event, "post", event_poster),
        ):
            x11.XCreateImage.return_value = 300
            x11.XCreateBitmapFromData.return_value = 400
            linux_x11.pump_frame(pygame.Surface((1, 1)))
        posted = [call.args[0] for call in event_poster.call_args_list]
        self.assertTrue(any(e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 for e in posted))

    def test_available_without_display_is_false(self):
        from aregagochi.platform import linux_x11

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DISPLAY", None)
            self.assertFalse(linux_x11.available())


class OverlayStartupTests(unittest.TestCase):
    def setUp(self):
        from aregagochi.platform import linux_x11

        self.overlay = linux_x11
        self.x11 = mock.Mock()
        self.xext = mock.Mock()
        self.x11.XOpenDisplay.return_value = 100
        self.x11.XDefaultScreen.return_value = 0
        self.x11.XRootWindow.return_value = 200
        self.x11.XCreateColormap.return_value = 300
        self.x11.XCreateWindow.return_value = 400
        self.x11.XCreateGC.return_value = 500
        self.x11.XSetErrorHandler.return_value = None
        self.x11.XGetGeometry.side_effect = self._geometry
        self.x11.XMatchVisualInfo.side_effect = self._visual
        self.xext.XShapeQueryVersion.side_effect = self._shape_version

    @staticmethod
    def _geometry(display, root, root_ret, x, y, width, height, border, depth):
        width._obj.value, height._obj.value, depth._obj.value = 1600, 900, 24
        return 1

    @staticmethod
    def _visual(display, screen, depth, visual_class, out):
        out._obj.visual, out._obj.depth = 600, depth
        return 1

    @staticmethod
    def _shape_version(display, major, minor):
        major._obj.value, minor._obj.value = 1, 1
        return 1

    def test_argb_overlay_uses_its_own_colormap_and_waits_for_x11(self):
        with mock.patch.dict(os.environ), mock.patch.object(
            self.overlay, "_load_libs", return_value=(self.x11, self.xext)
        ):
            self.addCleanup(self.overlay.close_overlay)
            self.assertEqual(self.overlay.open_overlay(), (1600, 900))
            call = self.x11.XCreateWindow.call_args.args
            self.assertEqual(call[7], 32)
            self.assertEqual(call[10], 0x2A0A)  # X.h: фон, рамка, override, события, цветовая карта
            attrs = call[11]._obj
            self.assertEqual(attrs.colormap, 300)
            self.assertEqual(attrs.override_redirect, 1)
            self.assertEqual(attrs.event_mask, 12)
            self.x11.XMapWindow.assert_called_once_with(100, 400)
            self.x11.XSync.assert_called_once_with(100, 0)

    def test_server_rejection_is_a_startup_error_and_closes_display(self):
        import ctypes

        def reject_window(display, discard):
            err = self.overlay.XErrorEvent(error_code=8, request_code=1)
            self.overlay._error_handler(display, ctypes.pointer(err))

        self.x11.XSync.side_effect = reject_window
        with mock.patch.dict(os.environ), mock.patch.object(
            self.overlay, "_load_libs", return_value=(self.x11, self.xext)
        ):
            with self.assertRaisesRegex(self.overlay.OverlayError, r"ошибка X11 8, запрос 1\.0"):
                self.overlay.open_overlay()
            self.x11.XCloseDisplay.assert_called_once_with(100)
            self.assertTrue(self.overlay.overlay_broken())


class PlatformLayerTests(unittest.TestCase):
    """Выбор режима платформой: с DISPLAY — оверлей, без — обычное окно."""

    def test_no_display_means_window_mode(self):
        import importlib

        import aregagochi.platform as platform

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DISPLAY", None)
            import aregagochi.platform.linux_x11 as lx
            importlib.reload(lx)   # поднять флаги модуля при пустом окружении
            self.assertFalse(lx.available())
        # перезагружаем общий слой уже при реальном окружении этой машины
        importlib.reload(platform)

    def test_desktop_request_never_opens_a_fallback_window(self):
        from aregagochi.app import DesktopUnavailable, Game
        from aregagochi import platform

        with mock.patch.object(platform, "DESKTOP_MODE_SUPPORTED", False):
            with mock.patch.object(Game, "_open_window") as open_window:
                with self.assertRaises(DesktopUnavailable):
                    Game(require_desktop=True)
                open_window.assert_not_called()

    def test_windows_module_stays_win32_only(self):
        """Win32-слой объявлен только на Windows (на Linux его не импортируем)."""
        import sys

        if sys.platform.startswith("win"):
            import aregagochi.platform.windows  # noqa: F401
        else:
            with self.assertRaises((ImportError, AttributeError, OSError)):
                import aregagochi.platform.windows  # noqa: F401


if __name__ == "__main__":
    unittest.main()
