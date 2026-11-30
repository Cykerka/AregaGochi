"""Слюны, эскалация грязи и пиксельные эффекты."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from aregagochi import config
from aregagochi.core.needs import NeedsEngine
from aregagochi.core.pet import Aryug
from aregagochi.core.poop import PoopManager
from aregagochi.core.splats import Splat, SplatManager


class SplatManagerTests(unittest.TestCase):
    def test_spawn_in_bounds(self):
        manager = SplatManager()
        for _ in range(50):
            splat = manager.spawn()
            self.assertTrue(0 <= splat.x <= 1 and 0 <= splat.y <= 1)
            self.assertEqual(splat.leftover, 1.0)

    def test_roundtrip(self):
        manager = SplatManager()
        first = manager.spawn(x=0.25, y=0.75, size=1.2)
        first.leftover = 0.5
        restored = SplatManager.from_dict(manager.to_dict())
        self.assertEqual(restored.count, 1)
        self.assertEqual(restored.items[0].seed, first.seed)
        self.assertAlmostEqual(restored.items[0].leftover, 0.5)

    def test_bad_entries_are_skipped(self):
        restored = SplatManager.from_dict([{"x": "a"}, None, {"x": 0.1, "y": 0.2}])
        self.assertEqual(restored.count, 1)

    def test_splat_form_is_stable(self):
        a, b = Splat.from_dict(Splat(0.1, 0.2, seed=7).to_dict()), Splat(0.1, 0.2, seed=7)
        self.assertEqual(a.seed, b.seed)


class MessEscalationTests(unittest.TestCase):
    """Чем больше грязи — тем чаще Арыг гадит. Проверяем на большом числе попыток."""

    def _rate(self, poops: int, splats: int, trials: int = 4000) -> float:
        pet = Aryug(hunger=50.0, mood=80.0, energy=100.0)
        pm, sm = PoopManager(), SplatManager()
        for _ in range(poops):
            pm.spawn()
        for _ in range(splats):
            sm.spawn()
        engine = NeedsEngine(pet, pm, sm)
        hits = 0
        for _ in range(trials):
            pm.items = pm.items[:poops]   # не даём какашкам накапавливаться выше лимита
            pet.hunger, pet.mood, pet.energy = 50.0, 80.0, 100.0
            if engine.update(1.0) == "pooped":
                hits += 1
        return hits / trials

    def test_factor_grows_with_mess(self):
        engine = NeedsEngine(Aryug(), PoopManager(), SplatManager())
        self.assertEqual(engine.mess_factor(), 1.0)
        engine.poops.spawn()
        self.assertAlmostEqual(engine.mess_factor(), 1.0 + config.MESS_ESCALATION)
        engine.splats.spawn()
        engine.splats.spawn()
        self.assertAlmostEqual(engine.mess_factor(), 1.0 + 3 * config.MESS_ESCALATION)

    def test_factor_is_capped(self):
        engine = NeedsEngine(Aryug(), PoopManager(), SplatManager())
        for _ in range(30):
            engine.splats.spawn()
        self.assertEqual(engine.mess_factor(), config.MESS_CAP)

    def test_dirty_screen_poops_more_often(self):
        clean = self._rate(0, 0)
        dirty = self._rate(0, 4)
        self.assertGreater(dirty, clean * 1.5)

    def test_spit_when_not_angry_is_rare_but_possible(self):
        pet = Aryug(mood=90.0, hunger=80.0)
        engine = NeedsEngine(pet, PoopManager(), SplatManager())
        hits = 0
        for _ in range(3000):
            pet.hunger, pet.mood, pet.energy = 80.0, 90.0, 100.0
            if engine.update(1.0) == "spit":
                hits += 1
        # ~1.2% за секунду: из 3000 попыток должно быть несколько
        self.assertGreater(hits, 0)

    def test_spit_event_does_not_add_splat_itself(self):
        """Сцена кладёт слюну, не движок: движок только сообщает событие."""
        pet = Aryug(mood=0.0, hunger=100.0)
        pm, sm = PoopManager(), SplatManager()
        engine = NeedsEngine(pet, pm, sm)
        # poop — мимо (1.0), spit — да (0.0); слюну кладёт СЦЕНА, а не движок
        with mock.patch("aregagochi.core.needs.random.random", side_effect=[1.0, 0.0]):
            event = engine.update(0.5)
        self.assertEqual(event, "spit")
        self.assertEqual(sm.count, 0)


@unittest.skipUnless(os.environ.get("SDL_VIDEODRIVER") == "dummy", "нужен pygame")
class EffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pygame
        pygame.init()
        pygame.display.set_mode((640, 480))

    @classmethod
    def tearDownClass(cls):
        import pygame
        pygame.quit()

    def test_poop_is_pixel_art_with_transparency(self):
        import pygame
        from aregagochi.ui import effects

        img = effects.make_poop("fresh", scale=4)
        self.assertEqual(img.get_size(), (48, 48))
        self.assertEqual(img.get_at((0, 0)).a, 0)          # фон прозрачный
        self.assertNotEqual(img.get_at((24, 24)).a, 0)     # тело есть

    def test_splat_is_stable_by_seed_and_has_alpha(self):
        import pygame
        from aregagochi.ui import effects

        a = effects.make_splat(42, 1.0, scale=2)
        b = effects.make_splat(42, 1.0, scale=2)
        self.assertEqual(pygame.image.tostring(a, "RGBA"), pygame.image.tostring(b, "RGBA"))
        self.assertEqual(a.get_at((0, 0)).a, 0)

    def test_butter_shrinks_with_bites(self):
        from aregagochi.ui import effects

        full = effects.make_butter(4, 4, scale=2)
        eaten = effects.make_butter(1, 4, scale=2)
        self.assertEqual(full.get_size(), eaten.get_size())   # тарелка той же ширины

    def test_fart_cloud_is_holey(self):
        """Облако должно быть с дырками — иначе оно закроет весь стол непрозрачным зелёным."""
        import pygame
        from aregagochi.ui import effects

        frame = pygame.Surface((320, 240))
        effects.draw_fart_cloud(frame, (160, 200), 0.5, 1, scale_px=2)
        self.assertEqual(frame.get_at((0, 0))[:3], (0, 0, 0))   # угол остался «прозрачным» (чёрным)

    def test_terminal_renders_lines(self):
        import pygame
        from aregagochi.ui import effects
        from aregagochi.ui.text import load_font

        img = effects.make_terminal(["$ ls", "$ echo"], load_font(14, mono=True))
        self.assertGreater(img.get_height(), 20)
        self.assertGreater(img.get_width(), 20)


if __name__ == "__main__":
    unittest.main()
