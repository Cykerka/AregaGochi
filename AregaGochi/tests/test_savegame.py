"""Тесты сохранений (core/savegame.py). Пишут только во временную папку."""

import tempfile
import unittest
from pathlib import Path

from aregagochi import config
from aregagochi.core import savegame
from aregagochi.core.pet import Aryug
from aregagochi.core.poop import PoopManager


class SavegameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_load_missing_returns_none(self):
        self.assertIsNone(savegame.load(self.dir))

    def test_save_and_load_roundtrip(self):
        pet = Aryug(hunger=42.0, mood=33.0, energy=88.0, age_hours=2.5, sleeping=True)
        poops = PoopManager()
        poops.spawn()
        poops.spawn()

        path = savegame.save(pet, poops, self.dir)

        self.assertEqual(path, self.dir / config.SAVE_FILE_NAME)
        self.assertTrue(path.is_file())
        self.assertFalse(path.with_suffix(".tmp").exists(), "временный файл должен быть переименован")

        loaded = savegame.load(self.dir)
        self.assertIsNotNone(loaded)
        loaded_pet, loaded_poops = loaded
        self.assertEqual(loaded_pet.hunger, 42.0)
        self.assertEqual(loaded_pet.mood, 33.0)
        self.assertTrue(loaded_pet.sleeping)
        self.assertAlmostEqual(loaded_pet.age_hours, 2.5)
        self.assertEqual(loaded_poops.count, 2)

    def test_broken_file_returns_none(self):
        path = self.dir / config.SAVE_FILE_NAME
        path.write_text("{ не json", encoding="utf-8")
        self.assertIsNone(savegame.load(self.dir))

    def test_save_creates_nested_dir(self):
        nested = self.dir / "a" / "b" / "c"
        savegame.save(Aryug(), PoopManager(), nested)
        self.assertTrue((nested / config.SAVE_FILE_NAME).is_file())

    def test_reset_removes_save(self):
        savegame.save(Aryug(hunger=10.0), PoopManager(), self.dir)
        self.assertTrue(savegame.load(self.dir))
        self.assertTrue(savegame.reset(self.dir))
        self.assertIsNone(savegame.load(self.dir))
        self.assertTrue(savegame.reset(self.dir))  # повторно — тоже ок

    def test_save_dir_is_os_specific(self):
        # Функция чистая: ничего не создаёт, просто возвращает путь вне проекта
        path = config.get_save_dir()
        self.assertEqual(path.name, "AregaGochi")
        self.assertFalse(path.is_relative_to(config.PROJECT_ROOT))


if __name__ == "__main__":
    unittest.main()
