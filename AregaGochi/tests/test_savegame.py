"""Тесты сохранений (core/savegame.py). Пишут только во временную папку."""

import json
import tempfile
import unittest
from pathlib import Path

from aregagochi import config
from aregagochi.core import savegame
from aregagochi.core.pet import Aryug


class SavegameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_load_missing_returns_none(self):
        self.assertIsNone(savegame.load_full(self.dir))

    def test_save_and_load_roundtrip(self):
        pet = Aryug(mood=33.0, age_hours=2.5, sleeping=True)

        path = savegame.save(pet, self.dir, scale=1.5)

        self.assertEqual(path, self.dir / config.SAVE_FILE_NAME)
        self.assertTrue(path.is_file())
        self.assertFalse(path.with_suffix(".tmp").exists(), "временный файл должен быть переименован")

        loaded = savegame.load_full(self.dir)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["pet"].mood, 33.0)
        self.assertTrue(loaded["pet"].sleeping)
        self.assertAlmostEqual(loaded["pet"].age_hours, 2.5)
        self.assertEqual(loaded["scale"], 1.5)

    def test_file_is_version_three_and_readable_utf8(self):
        savegame.save(Aryug(mood=55.0), self.dir, scale=1.0)
        path = self.dir / config.SAVE_FILE_NAME
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(data["version"], 3)
        self.assertEqual(config.SAVE_FORMAT_VERSION, 3)
        self.assertIn("mood", data["pet"])
        self.assertNotIn("hunger", data["pet"])
        self.assertNotIn("ignoring", data["pet"])
        self.assertNotIn("\\u", raw, "кириллица должна остаться кириллицей")

    def test_broken_file_returns_none(self):
        path = self.dir / config.SAVE_FILE_NAME
        path.write_text("{ не json", encoding="utf-8")
        self.assertIsNone(savegame.load_full(self.dir))

    def test_missing_scale_defaults_to_one(self):
        path = self.dir / config.SAVE_FILE_NAME
        path.write_text(json.dumps({"version": 3, "pet": {"mood": 50}}), encoding="utf-8")
        self.assertEqual(savegame.load_full(self.dir)["scale"], 1.0)

    def test_save_creates_nested_dir(self):
        nested = self.dir / "a" / "b" / "c"
        savegame.save(Aryug(), nested)
        self.assertTrue((nested / config.SAVE_FILE_NAME).is_file())

    def test_reset_removes_save(self):
        savegame.save(Aryug(mood=10.0), self.dir)
        self.assertTrue(savegame.load_full(self.dir))
        self.assertTrue(savegame.reset(self.dir))
        self.assertIsNone(savegame.load_full(self.dir))
        self.assertTrue(savegame.reset(self.dir))  # повторно — тоже ок

    def test_save_dir_is_os_specific(self):
        # Функция чистая: ничего не создаёт, просто возвращает путь вне проекта
        path = config.get_save_dir()
        self.assertEqual(path.name, "AregaGochi")
        self.assertFalse(path.is_relative_to(config.PROJECT_ROOT))


if __name__ == "__main__":
    unittest.main()
