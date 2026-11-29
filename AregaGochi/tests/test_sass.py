"""Тесты движка наглости (core/sass.py)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aregagochi import config
from aregagochi.core.sass import IDLE_CATEGORIES, SassEngine

PHRASES = {
    "categories": {
        "pooped": ["Па-па-пу", "Второй вариант"],
        "rude": ["Ругань"],
        "joke": ["Шутка"],
    }
}


class SassTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "phrases.json"
        self.path.write_text(json.dumps(PHRASES, ensure_ascii=False), encoding="utf-8")
        self.engine = SassEngine(self.path)

    def test_event_returns_phrase_from_category(self):
        self.assertIn(self.engine.on_event("pooped"), PHRASES["categories"]["pooped"])

    def test_unknown_event_falls_back_to_rude(self):
        self.assertEqual(self.engine.on_event("no_such_event"), "Ругань")

    def test_event_bypasses_cooldown(self):
        self.engine.on_event("pooped")
        self.assertIsNotNone(self.engine.on_event("pooped"))

    def test_no_same_phrase_twice_in_a_row(self):
        self.assertNotEqual(self.engine.on_event("pooped"), self.engine.on_event("pooped"))

    def test_idle_quip_respects_cooldown(self):
        self.engine.on_event("pooped")
        with mock.patch("aregagochi.core.sass.random.random", return_value=0.0):
            self.assertIsNone(self.engine.idle_quip(1.0))

    def test_idle_quip_fires_when_cooldown_over(self):
        with mock.patch("aregagochi.core.sass.random.random", return_value=0.0), \
             mock.patch("aregagochi.core.sass.random.choice", side_effect=lambda seq: seq[0]):
            quip = self.engine.idle_quip(1.0)
        self.assertIn(quip, PHRASES["categories"]["joke"])  # bored нет → первая доступная = joke
        self.assertEqual(self.engine.cooldown, config.SASS_COOLDOWN_SECONDS)

    def test_missing_file_uses_fallback(self):
        engine = SassEngine(Path(self.tmp.name) / "nope.json")
        self.assertTrue(engine.on_event("anything"))

    def test_broken_file_uses_fallback(self):
        self.path.write_text("{ это не json", encoding="utf-8")
        engine = SassEngine(self.path)
        self.assertTrue(engine.on_event("pooped"))

    def test_real_phrases_file_loads(self):
        engine = SassEngine(config.PHRASES_FILE)
        for event in ("feed_ok", "feed_refused", "play_ok", "too_tired", "sleep_command",
                      "woken_up", "sleeping", "cleaned", "nothing_to_clean", "pooped",
                      "fart", "spit"):
            self.assertIn(event, engine.categories, f"В phrases.json нет категории {event}")
            self.assertTrue(engine.on_event(event))

    def test_real_phrases_have_idle_categories_and_volume(self):
        engine = SassEngine(config.PHRASES_FILE)
        for category in IDLE_CATEGORIES:
            self.assertIn(category, engine.categories, f"В phrases.json нет фоновой категории {category}")
        for name, phrases in engine.categories.items():
            self.assertGreaterEqual(len(phrases), 3, f"В категории {name} меньше трёх фраз")
        self.assertGreaterEqual(sum(len(p) for p in engine.categories.values()), 150)
        # Ни одна фраза не потерялась при загрузке: всё непустое и без переносов
        for phrases in engine.categories.values():
            for phrase in phrases:
                self.assertTrue(phrase.strip())
                self.assertNotIn("\n", phrase)


if __name__ == "__main__":
    unittest.main()
