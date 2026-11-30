"""Smoke-тест всей сцены: pygame с фиктивным видеодрайвером, окно не нужно.

Проверяем, что MainScene можно создать, погонять кадры, нажать кнопки,
нарисовать и сохраниться — без единого исключения.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_window_show_reaches_the_punchline(self):
        from aregagochi.ui.main_scene import MainScene

        with tempfile.TemporaryDirectory() as tmp, patch("random.random", return_value=1.0):
            scene = MainScene(save_dir=Path(tmp))
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
            self.assertTrue(scene.bubble.visible)
            scene.update(config.COMEDY_PAUSE_SECONDS - 0.1)
            self.assertIsNone(scene.comedy.card)
            energy = scene.pet.energy
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
            self.assertEqual(scene.pet.energy, energy)
            scene.update(0.2)
            self.assertFalse(scene.bubble.visible)
            self.assertEqual(scene.comedy.card[0], "ОТЗЫВ ИЗ ЗАЛА")
            scene.draw(pygame.display.get_surface())

    def test_window_butter_produces_a_cloud_and_receipt(self):
        from aregagochi.ui.main_scene import MainScene

        with tempfile.TemporaryDirectory() as tmp, patch("random.random", return_value=1.0):
            scene = MainScene(save_dir=Path(tmp))
            button = scene.buttons.buttons[4]
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=button.rect.center))
            self.assertEqual(scene.butter_bites, config.BUTTER_BITES)
            scene.update(config.BUTTER_SIT_SECONDS + config.BUTTER_BITES * config.BUTTER_BITE_SECONDS + 0.1)
            self.assertEqual(scene.butter_bites, 0)
            self.assertGreater(scene.fart_timer, 0)
            scene.update(config.COMEDY_PAUSE_SECONDS + 0.1)
            self.assertEqual(scene.comedy.card[0], "АКТ О ВЫХЛОПЕ")
            scene.draw(pygame.display.get_surface())

    def test_app_builds_window(self):
        from aregagochi.app import Game
        game = Game(windowed=True)  # dummy-драйвер: окно не появится
        self.assertEqual(game.screen.get_size(), config.WINDOW_SIZE)


if __name__ == "__main__":
    unittest.main()
