"""Тесты Арыга (core/pet.py). Слой core не импортирует pygame — тесты идут без окна.

Запуск: python -m unittest discover -s tests -v   (или pytest)
"""

import unittest

from aregagochi.core.pet import Aryug, Mood


class PetTests(unittest.TestCase):
    def test_new_pet_is_full_and_happy(self):
        pet = Aryug()
        self.assertEqual(pet.hunger, 100.0)
        self.assertEqual(pet.mood, 100.0)
        self.assertEqual(pet.energy, 100.0)
        self.assertEqual(pet.age_hours, 0.0)
        self.assertIs(pet.mood_state, Mood.HAPPY)
        self.assertFalse(pet.sleeping)

    def test_age_grows_with_time(self):
        pet = Aryug()
        pet.update(1800.0)
        self.assertAlmostEqual(pet.age_hours, 0.5)

    def test_mood_thresholds(self):
        pet = Aryug()
        pet.mood = 60.0
        self.assertIs(pet.mood_state, Mood.NEUTRAL)
        pet.mood = 30.0
        self.assertIs(pet.mood_state, Mood.SAD)
        pet.mood = 20.0
        self.assertIs(pet.mood_state, Mood.ANGRY)
        pet.mood = 100.0
        pet.hunger = 5.0
        self.assertIs(pet.mood_state, Mood.ANGRY)
        pet.hunger = 100.0
        pet.energy = 10.0
        self.assertIs(pet.mood_state, Mood.SAD)
        pet.sleeping = True
        self.assertIs(pet.mood_state, Mood.SLEEPING)

    def test_clamp(self):
        pet = Aryug()
        pet.hunger = 150.0
        pet.mood = -5.0
        pet.clamp()
        self.assertEqual(pet.hunger, 100.0)
        self.assertEqual(pet.mood, 0.0)

    def test_dict_roundtrip(self):
        pet = Aryug(hunger=55.5, mood=40.0, energy=77.0, age_hours=1.25, sleeping=True)
        restored = Aryug.from_dict(pet.to_dict())
        self.assertEqual(restored.hunger, 55.5)
        self.assertEqual(restored.mood, 40.0)
        self.assertEqual(restored.energy, 77.0)
        self.assertAlmostEqual(restored.age_hours, 1.25)
        self.assertTrue(restored.sleeping)

    def test_from_dict_ignores_garbage(self):
        restored = Aryug.from_dict({"hunger": "много", "unknown_field": 1, "sleeping": 1})
        self.assertEqual(restored.hunger, 100.0)
        self.assertTrue(restored.sleeping)

    def test_immortal(self):
        pet = Aryug(hunger=0, mood=0, energy=0)
        self.assertTrue(pet.is_alive())


if __name__ == "__main__":
    unittest.main()
