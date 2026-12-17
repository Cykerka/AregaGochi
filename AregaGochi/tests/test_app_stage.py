import tempfile
import unittest
from pathlib import Path

import pygame

from aregagochi.core.reactions import ANIMATIONS
from aregagochi.ui.app_stage import SCENES
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import VisitPlayer


class AppStageTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((480, 320))
        self.blank = bytes(480*320*3)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scene = DesktopScene(save_dir=Path(tmp.name))
        self.scene._mouse_pos = lambda: (-100, -100)
        self.player = VisitPlayer(self.scene, 14)
        self.d = self.player.director
        self.d.rng.seed(41)

    def launch(self, name, side):
        self.d.start("game", 14)
        self.d.animation = name
        self.d.script = ("Проба на маленьком экране.",)
        self.player.mark = None
        self.player.update(.001)
        self.player.side = self.scene.facing = side
        self.player.home = 110 if side == 1 else 370
        self.player.update(self.d.beats[0][1])

    def test_every_prop_on_both_sides_and_empty_last_frame(self):
        self.assertEqual(set(SCENES), ANIMATIONS)
        for name in SCENES:
            for side, scale in ((-1, 1), (1, 8)):
                with self.subTest(name=name, side=side):
                    self.scene.set_pixel_k(scale)
                    self.launch(name, side)
                    for step in (.04, .25, .2, .2, .2, .1):
                        self.player.update(self.d.beats[1][1]*step)
                        self.player.draw(self.screen)
                        self.assertFalse(self.player.low_motion())
                        self.assertTrue(self.screen.get_rect().contains(self.scene.stage_rect))
                        self.assertFalse(self.scene.bubble.rect.colliderect(self.scene.stage_rect))
                    self.player.update(.1)
                    self.player.update(self.d.beats[-1][1]*.99)
                    self.player.draw(self.screen)
                    self.assertFalse(self.scene.bubble.visible)
                    self.assertTrue(pygame.image.tobytes(self.screen, "RGB") == self.blank)
                    self.player.update(.1)
                    self.player.draw(self.screen)
                    self.assertIsNone(self.scene.stage_rect)

    def test_switch_and_cancel_do_not_retain_props(self):
        for name in SCENES:
            self.launch(name, -1)
            self.player.update(1.3)
            self.player.draw(self.screen)
            self.assertNotEqual(pygame.image.tobytes(self.screen, "RGB"), self.blank)
            self.d.nap()
            self.player.update(.01)
            self.player.draw(self.screen)
            self.assertIsNone(self.scene.stage_rect)
            self.assertFalse(self.scene.bubble.visible)
            self.assertTrue(pygame.image.tobytes(self.screen, "RGB") == self.blank)

    def test_profile_debuts_use_matching_gear_and_actor_hitbox(self):
        for app, animation, outfit in (("cinema", "premiere", "tux"),
                                        ("resolve", "premiere", "tux"),
                                        ("minecraft", "mine", "miner"),
                                        ("browser", "banner", "detective")):
            with self.subTest(app=app):
                self.d.start(app, 14)
                self.assertEqual((self.d.animation, self.d.costume), (animation, outfit))
                self.player.mark = None
                self.player.update(.001)
                self.player.update(self.d.beats[0][1])
                self.player.update(self.d.beats[1][1]*.47)
                self.player.draw(self.screen)
                self.assertTrue(self.screen.get_rect().contains(self.scene.stage_rect))
                self.assertFalse(self.scene.bubble.rect.colliderect(self.scene.stage_rect))
