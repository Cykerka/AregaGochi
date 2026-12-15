import tempfile
import unittest
from pathlib import Path

import pygame
from aregagochi.ui.desktop_scene import DesktopScene, STATE_DRAG
from aregagochi.ui.visit_player import VisitPlayer
from aregagochi.core.catalog import WARDROBE
from aregagochi.ui.actor import gear


class StageTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((800, 480))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scene = DesktopScene(save_dir=Path(tmp.name))
        self.scene._mouse_pos = lambda: (-1000, -1000)
        self.player = VisitPlayer(self.scene, 14)
        self.d = self.player.director
        self.d.rng.seed(1)

    def pose(self, kind, beat, frac):
        self.d.start(kind, 14)
        self.player.update(.01)
        for i in range(beat):
            self.player.update(self.d.beats[i][1])
        self.player.update(self.d.beats[beat][1]*frac)
        self.player.draw(self.screen)

    def test_skateboard_drag_follows_picture(self):
        self.pose("045", 1, .7)
        hit = self.scene.stage_rect
        self.assertGreater(abs(hit.centerx - self.scene.x), 200)
        self.assertFalse(self.scene._on_mouse_down(self.scene._pet_rect().center))
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertEqual(self.scene.x, hit.centerx)
        self.player.draw(self.screen)
        self.assertIsNone(self.scene.stage_rect)

    def test_watch_is_silent_at_edge(self):
        self.pose("watch", 1, .6)
        self.assertFalse(self.scene.bubble.visible)
        hit = self.scene.stage_rect
        self.assertTrue(hit.left < 0 or hit.right > 800)

    def test_wardrobe_and_instruments_have_pixels(self):
        for key in (set(WARDROBE) | {"game", "sax", "detective"}) - {"auto"}:
            self.assertTrue(gear(key, 0).get_bounding_rect().width, key)

    def test_crowd_catches_hero(self):
        self.pose("mob", 3, .6)
        self.assertEqual(self.scene.stage_rect.width, 0)
        self.assertTrue(pygame.surfarray.array2d(self.screen).any())

    def test_timing_not_padded_to_a_minute(self):
        self.d.start("045", 14)
        self.assertLess(sum(t for _, t in self.d.beats), 30)

    def test_airborne_actor_is_draggable_and_clear_of_caption(self):
        for kind in ("022", "023", "028"):
            with self.subTest(kind=kind):
                self.pose(kind, 1, .26)
                hit = self.scene.stage_rect
                self.assertTrue(self.screen.get_rect().contains(hit))
                self.assertFalse(self.scene.bubble.rect.colliderect(hit))
                if kind != "028":
                    self.assertLess(hit.bottom, self.scene.floor_y())
        self.pose("023", 1, .25)
        hit = self.scene.stage_rect
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertEqual(self.scene.x, hit.centerx)
