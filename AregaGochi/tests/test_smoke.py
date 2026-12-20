"""Smoke-тест всей сцены: pygame с фиктивным видеодрайвером, окно не нужно.

Проверяем, что DesktopScene можно создать, погонять кадры, погладить,
уложить спать, нарисовать и сохраниться — без единого исключения.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
    HAVE_PYGAME = True
except ImportError:
    HAVE_PYGAME = False

from aregagochi import config


@unittest.skipUnless(HAVE_PYGAME, "нужен pygame: pip install -r requirements.txt")
class SmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(config.WINDOW_SIZE)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def _scene(self, folder: Path):
        from aregagochi.ui.desktop_scene import DesktopScene

        scene = DesktopScene(save_dir=folder)
        scene.invisible = False
        scene.first_appearance = False
        scene.vanish_timer = 10_000.0
        scene.mischief.remaining = 10_000.0
        return scene

    def test_scene_runs_and_reacts(self):
        with tempfile.TemporaryDirectory() as tmp, patch_random():
            scene = self._scene(Path(tmp))
            surface = pygame.display.get_surface()
            self.assertIsNotNone(surface)

            for _ in range(90):
                scene.update(1 / config.FPS)
                scene.draw(surface)

            # Погладить кликом
            mood = scene.pet.mood
            rect = scene._pet_rect()
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
            with mock.patch("time.monotonic", return_value=scene.pending_pet[0]):
                scene.resolve_tap()
            self.assertGreaterEqual(scene.pet.mood, mood)
            self.assertTrue(scene.bubble.visible)

            # Уложить спать через собственное меню
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100)))
            sleep_row = next(row for row, action, _label, _checked in scene.menu_rects
                             if action == "sleep")
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=sleep_row.center))
            self.assertTrue(scene.pet.sleeping)

            for _ in range(30):
                scene.update(1 / config.FPS)
                scene.draw(surface)

            scene.save()
            files = list(Path(tmp).iterdir())
            self.assertEqual([f.name for f in files], [config.SAVE_FILE_NAME])

            scene2 = self._scene(Path(tmp))
            self.assertTrue(scene2.pet.sleeping)

    def test_app_builds_window(self):
        from aregagochi.app import Game
        from aregagochi.ui.desktop_scene import DesktopScene

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("aregagochi.config.get_save_dir", return_value=Path(tmp)):
            game = Game(windowed=True)  # dummy-драйвер: окно не появится
            self.assertEqual(game.screen.get_size(), config.WINDOW_SIZE)
            self.assertIsInstance(game.scene, DesktopScene)
            self.assertFalse(game.linux_overlay)


class patch_random:
    """Контекст: random.random → 1.0, чтобы сцена не уходила в случайности."""

    def __enter__(self):
        self._patch = mock.patch("random.random", return_value=1.0)
        self._patch.start()

    def __exit__(self, *_exc):
        self._patch.stop()


if __name__ == "__main__":
    unittest.main()
