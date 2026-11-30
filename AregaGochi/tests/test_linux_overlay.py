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

        # 10 px ширина: stride по умолчанию 4 байта; бит (y, x) в байте stride*y + x//8
        alpha = bytearray(2 * 10)
        alpha[0] = 255                  # (0, 0)
        alpha[10 + 9] = 255             # (1, 9): строка 1, x = 9
        bits = linux_x11.mask_bytes(bytes(alpha), 10, 2)
        self.assertEqual(len(bits), 2 * 4)
        self.assertEqual(bits[0], 0b00000001)   # x=0 → бит 0
        self.assertEqual(bits[5], 0b00000010)   # x=9 → байт 4+1, бит 1

    def test_available_without_display_is_false(self):
        from aregagochi.platform import linux_x11

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DISPLAY", None)
            self.assertFalse(linux_x11.available())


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
