"""Тесты времени и какашек (core/needs.py, core/poop.py, core/actions.py)."""

import unittest
from unittest import mock

from aregagochi import config
from aregagochi.core import actions
from aregagochi.core.needs import NeedsEngine
from aregagochi.core.pet import Aryug
from aregagochi.core.poop import Poop, PoopManager


class NeedsTests(unittest.TestCase):
    def setUp(self):
        self.pet = Aryug()
        self.poops = PoopManager()
        self.engine = NeedsEngine(self.pet, self.poops)

    def test_stats_decay_over_an_hour(self):
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            self.engine.update(3600.0)
        self.assertAlmostEqual(self.pet.hunger, 100.0 - config.HUNGER_DECAY_PER_HOUR)
        self.assertAlmostEqual(self.pet.energy, 100.0 - config.ENERGY_DECAY_PER_HOUR)
        self.assertAlmostEqual(self.pet.mood, 100.0 - config.MOOD_DECAY_PER_HOUR)
        self.assertAlmostEqual(self.pet.age_hours, 1.0)

    def test_stats_never_go_below_zero(self):
        self.engine.update(100 * 3600.0)
        self.assertEqual(self.pet.hunger, 0.0)
        self.assertEqual(self.pet.energy, 0.0)
        self.assertEqual(self.pet.mood, 0.0)

    def test_sleep_restores_energy_and_slows_hunger(self):
        self.pet.sleeping = True
        self.pet.energy = 50.0
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            self.engine.update(600.0)
        self.assertGreater(self.pet.energy, 50.0)
        self.assertAlmostEqual(self.pet.hunger, 100.0 - config.HUNGER_DECAY_PER_HOUR * config.SLEEP_HUNGER_FACTOR / 6)

    def test_wakes_up_when_fully_recharged(self):
        self.pet.sleeping = True
        self.pet.energy = 99.95
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            # один тик длиной MIN_SLEEP_SECONDS: просыпается в его конце
            event = self.engine.update(config.MIN_SLEEP_SECONDS)
        self.assertEqual(event, "woken_up")
        self.assertFalse(self.pet.sleeping)

    def test_poop_event_without_spawning(self):
        """Движок только сообщает «сходил» — какашку кладёт сцена."""
        with mock.patch("aregagochi.core.needs.random.random", return_value=0.0):
            event = self.engine.update(1.0)
        self.assertEqual(event, "pooped")
        self.assertEqual(self.poops.count, 0)
        self.assertTrue(0.3 <= self.poops.spawn(0.5, 0.9).x <= 0.7)

    def test_poop_cap(self):
        for _ in range(config.POOP_MAX_ON_SCREEN):
            self.poops.spawn()
        with mock.patch("aregagochi.core.needs.random.random", return_value=0.0):
            event = self.engine.update(1.0)
        self.assertNotEqual(event, "pooped")
        self.assertEqual(self.poops.count, config.POOP_MAX_ON_SCREEN)
        self.assertIn(event, ("spit", "fart"))  # не злой → плевок или пук, но не какашка

    def test_fart_event(self):
        for _ in range(config.POOP_MAX_ON_SCREEN):
            self.poops.spawn()           # какашек максимум → остаётся только пук
        self.pet.mood = 60.0             # не злой
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            # первый вызов random (spit, шанс 0.012) мимо; второй (fart, шанс 0.03) — попадание
            with mock.patch("aregagochi.core.needs.random.random", side_effect=[0.5, 0.0]):
                event = self.engine.update(1.0)
        self.assertEqual(event, "fart")

    def test_spit_event_when_angry(self):
        for _ in range(config.POOP_MAX_ON_SCREEN):
            self.poops.spawn()
        self.pet.mood = 10.0             # ANGRY
        with mock.patch("aregagochi.core.needs.random.random", return_value=0.0):
            event = self.engine.update(1.0)
        self.assertEqual(event, "spit")

    def test_no_body_noise_with_bad_luck(self):
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            self.assertIsNone(self.engine.update(1.0))

    def test_poops_drain_mood_faster(self):
        for _ in range(5):
            self.poops.spawn()
        with mock.patch("aregagochi.core.needs.random.random", return_value=1.0):
            self.engine.update(600.0)
        expected = 100.0 - (config.MOOD_DECAY_PER_HOUR + 5 * config.POOP_MOOD_PENALTY_PER_HOUR) / 6
        self.assertAlmostEqual(self.pet.mood, expected)


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.pet = Aryug()
        self.poops = PoopManager()

    def test_feed(self):
        self.pet.hunger = 50.0
        self.assertEqual(actions.apply(actions.Action.FEED, self.pet, self.poops), "feed_ok")
        self.assertEqual(self.pet.hunger, 50.0 + config.FEED_HUNGER)

    def test_feed_refused_when_full(self):
        self.assertEqual(actions.apply(actions.Action.FEED, self.pet, self.poops), "feed_refused")
        self.assertEqual(self.pet.hunger, 100.0)

    def test_play(self):
        self.pet.mood = 50.0
        self.assertEqual(actions.apply(actions.Action.PLAY, self.pet, self.poops), "play_ok")
        self.assertEqual(self.pet.mood, 50.0 + config.PLAY_MOOD_GAIN)
        self.assertEqual(self.pet.energy, 100.0 - config.PLAY_ENERGY_COST)

    def test_play_refused_when_tired(self):
        self.pet.energy = 10.0
        self.assertEqual(actions.apply(actions.Action.PLAY, self.pet, self.poops), "too_tired")

    def test_sleep_toggle(self):
        self.assertEqual(actions.apply(actions.Action.SLEEP, self.pet, self.poops), "sleep_command")
        self.assertTrue(self.pet.sleeping)
        self.assertEqual(actions.apply(actions.Action.SLEEP, self.pet, self.poops), "woken_up")
        self.assertFalse(self.pet.sleeping)

    def test_sleeping_blocks_feed_and_play(self):
        self.pet.sleeping = True
        self.assertEqual(actions.apply(actions.Action.FEED, self.pet, self.poops), "sleeping")
        self.assertEqual(actions.apply(actions.Action.PLAY, self.pet, self.poops), "sleeping")

    def test_clean(self):
        self.assertEqual(actions.apply(actions.Action.CLEAN, self.pet, self.poops), "nothing_to_clean")
        self.poops.spawn()
        self.poops.spawn()
        self.assertEqual(actions.apply(actions.Action.CLEAN, self.pet, self.poops), "cleaned")
        self.assertEqual(self.poops.count, 0)


class PoopTests(unittest.TestCase):
    def test_roundtrip(self):
        manager = PoopManager()
        manager.spawn()
        restored = PoopManager.from_dict(manager.to_dict())
        self.assertEqual(restored.count, 1)
        self.assertAlmostEqual(restored.items[0].x, manager.items[0].x)

    def test_broken_entries_skipped(self):
        restored = PoopManager.from_dict([{"x": "много"}, {"x": 0.5, "y": 0.8}, "мусор"])
        self.assertEqual(restored.count, 1)

    def test_update_ages(self):
        poop = Poop(0.5, 0.8)
        manager = PoopManager()
        manager.items.append(poop)
        manager.update(2.5)
        self.assertAlmostEqual(poop.age, 2.5)


if __name__ == "__main__":
    unittest.main()
