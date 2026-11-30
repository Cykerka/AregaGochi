"""Тесты загрузки спрайта: сплошной фон убирается, детали внутри остаются, пиксель-арт без мыла.

Пример строится на честной сетке 15×15: красный блок 8×12 «пикселей», внутри —
чёрная «деталь» ровно в 1 пиксель арта. Деталь того же цвета, что и фон, но НЕ
соединена с ним — должна остаться.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
    HAVE_PYGAME = True
except ImportError:
    HAVE_PYGAME = False

from aregagochi.ui import sprites

GRID = 15                                   # размер «пикселя» примера
BLOCK = (90, 120, 7 * GRID, 11 * GRID)      # x, y, w, h — 7×11 «пикселей»
DETAIL = (90 + 3 * GRID, 120 + 4 * GRID, GRID, GRID)   # 1 пиксель арта внутри блока


def _make_sample(path: Path, with_hole: bool = False) -> None:
    """Чёрный холст, красный блок на сетке 15, внутри — чёрная «деталь» в 1 пиксель арта.

    with_hole: деталь соединена с фоном чёрной щелью в 1 пиксель (как обувь через контур)
    — заливка фона должна «протечь» в неё, а _fill_enclosed_holes — вернуть.
    """
    img = pygame.Surface((300, 400))
    img.fill((0, 0, 0))
    pygame.draw.rect(img, (200, 50, 50), BLOCK)
    pygame.draw.rect(img, (0, 0, 0), DETAIL)
    if with_hole:
        # щель от верхнего края блока вниз до детали
        pygame.draw.rect(img, (0, 0, 0), (DETAIL[0], BLOCK[1], GRID, DETAIL[1] - BLOCK[1]))
    pygame.image.save(img, str(path))


@unittest.skipUnless(HAVE_PYGAME, "нужен pygame: pip install -r requirements.txt")
class SpriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((480, 640))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_find_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(sprites.find_image(Path(tmp)))
            _make_sample(Path(tmp) / "b.png")
            _make_sample(Path(tmp) / "a.png")
            self.assertEqual(sprites.find_image(Path(tmp)).name, "a.png")

    def test_pygame_path_removes_background_keeps_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aryug.png"
            _make_sample(path)
            surface = sprites._load_with_pygame(path)
            self.assertEqual(surface.get_height(), BLOCK[3])            # обрезан по содержимому
            self.assertEqual(surface.get_width(), BLOCK[2])
            self.assertEqual(surface.get_at((10, 10)).a, 255)            # красный блок
            self.assertEqual(tuple(surface.get_at((10, 10)))[:3], (200, 50, 50))
            detail = (DETAIL[0] - BLOCK[0] + 5, DETAIL[1] - BLOCK[1] + 5)
            self.assertEqual(surface.get_at(detail).a, 255)             # чёрная деталь внутри
            self.assertLessEqual(max(surface.get_at(detail)[:3]), 12)    # …поднята до почти-чёрного

    def test_detect_grid(self):
        """Размер «пикселя» примера (15) определяется по длинам одноцветных прогонов."""
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("нужен Pillow")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aryug.png"
            _make_sample(path)
            img = Image.open(path).convert("RGBA")
            bg = sprites._border_color(img)
            sprites._key_out_background(img, bg)
            self.assertEqual(sprites._detect_grid(img, tuple(bg[:3])), GRID)

    def test_enclosed_black_hole_is_restored(self):
        """Чёрная деталь, соединённая с фоном щелью в 1 пиксель, не должна пропасть."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aryug.png"
            _make_sample(path, with_hole=True)
            native = sprites.load_character(path)
            self.assertIsNotNone(native)
            detail = (3 + 1, 4 + 1)              # пиксель детали с учётом контура
            self.assertEqual(native.get_at(detail).a, 255)
            self.assertLessEqual(max(native.get_at(detail)[:3]), 12)
            # красный рядом цел
            self.assertGreater(native.get_at((detail[0] + 1, detail[1]))[0], 150)

    def test_load_character_native_is_crisp(self):
        """Полный путь (Pillow): фон убран, деталь внутри цела, альфа только 0/255, размер кратен нативному."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aryug.png"
            _make_sample(path)
            native = sprites.load_character(path)
            self.assertIsNotNone(native)
            # 8×12 пикселей арта + контур по 1 пикслю с каждой стороны
            self.assertEqual(native.get_size(), (BLOCK[2] // GRID + 2, BLOCK[3] // GRID + 2))
            # Деталь (1 пиксель арта) осталась чёрной-непрозрачной
            detail = (3 + 1, 4 + 1)
            self.assertEqual(native.get_at(detail).a, 255)
            self.assertLessEqual(max(native.get_at(detail)[:3]), 12)
            # Красный — чистый, без примеси чёрного фона (нет тёмного ореола)
            self.assertGreaterEqual(tuple(native.get_at((4 + 1, 6 + 1)))[:3], (190, 40, 40))
            # Альфа только 0 или 255 — полуторных пикселей нет
            alphas = {native.get_at((x, y)).a for x in range(native.get_width()) for y in range(native.get_height())}
            self.assertTrue(alphas <= {0, 255}, alphas)
            # Прозрачные пиксели: после _restore_outline весь силуэт (включая контур
            # в 1 пиксель арта) НЕПРОЗРАЧЕН — угол это контур NEAR_BLACK с альфой 255.
            corner = native.get_at((0, 0))
            self.assertEqual(tuple(corner)[:3], sprites.NEAR_BLACK)
            self.assertEqual(corner.a, 255)

            # target_height → увеличение только в целое число раз
            big = sprites.load_character(path, 150)
            self.assertEqual(big.get_height() % native.get_height(), 0)
            self.assertAlmostEqual(big.get_height(), 150, delta=native.get_height())
            k = big.get_height() // native.get_height()
            self.assertGreater(big.get_at((3 * k, 6 * k))[0], 150)       # красный

    def test_load_character_broken_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.png"
            path.write_bytes(b"not a png")
            self.assertIsNone(sprites.load_character(path))

    def test_tinted_changes_color_not_size(self):
        source = pygame.Surface((20, 30), pygame.SRCALPHA)
        source.fill((200, 200, 200, 255))
        tinted = sprites.tinted(source, (255, 100, 100))
        self.assertEqual(tinted.get_size(), (20, 30))
        r, g, b, a = tinted.get_at((5, 5))
        self.assertEqual((r, a), (200, 255))
        self.assertLess(g, 120)


if __name__ == "__main__":
    unittest.main()
