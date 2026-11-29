"""Smoke-тест всей сцены: pygame с фиктивным видеодрайвером, окно не нужно.

Проверяем, что MainScene можно создать, погонять кадры, нажать кнопки,
нарисовать и сохраниться — без единого исключения.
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

    def test_scene_runs_and_reacts(self):
        from aregagochi.ui.main_scene import MainScene

        with tempfile.TemporaryDirectory() as tmp:
            scene = MainScene(save_dir=Path(tmp))
            surface = pygame.display.get_surface()
            self.assertIsNotNone(surface)

            for _ in range(90):
                scene.update(1 / config.FPS)
                scene.draw(surface)

            # Покормить по цифре 1
            scene.pet.hunger = 40.0
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1))
            self.assertEqual(scene.pet.hunger, 40.0 + config.FEED_HUNGER)
            self.assertTrue(scene.bubble.visible)

            # Уложить спать кликом по третьей кнопке
            w, h = config.WINDOW_SIZE
            btn = scene.buttons.buttons[2]
            pos = btn.rect.center
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
            self.assertTrue(scene.pet.sleeping)

            # Пока спит — кормить нельзя
            hunger_before = scene.pet.hunger
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1))
            self.assertEqual(scene.pet.hunger, hunger_before)

            for _ in range(30):
                scene.update(1 / config.FPS)
                scene.draw(surface)

            scene.save()
            files = list(Path(tmp).iterdir())
            self.assertEqual([f.name for f in files], [config.SAVE_FILE_NAME])

            # Перезагрузка из сейва
            scene2 = MainScene(save_dir=Path(tmp))
            self.assertTrue(scene2.pet.sleeping)

    def test_app_builds_window(self):
        from aregagochi.app import Game
        game = Game(windowed=True)  # dummy-драйвер: окно не появится
        self.assertEqual(game.screen.get_size(), config.WINDOW_SIZE)


if __name__ == "__main__":
    unittest.main()
