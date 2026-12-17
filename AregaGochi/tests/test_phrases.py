"""Подпись Арыга: точная фраза, без перестановок и с запасом частоты."""

import collections
import unittest

from aregagochi import config
from aregagochi.core.sass import SassEngine

CANON = "От твоих рук Виндой пахнет. Мойся."


class PhraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = SassEngine(config.PHRASES_FILE)
        cls.all = [phrase for values in cls.engine.categories.values() for phrase in values]

    def test_signature_phrase_is_exact(self):
        self.assertIn(CANON, self.all)

    def test_no_wrong_reorderings_or_words(self):
        joined = "\n".join(self.all)
        for bad in ("пахнет Виндой", "пахнет виндой", "вином", "мулься", "блять"):
            self.assertNotIn(bad, joined, f"не должно быть: {bad}")

    def test_canonical_phrase_is_the_most_frequent_single_line(self):
        counts = collections.Counter(self.all)
        canonical = counts[CANON]
        self.assertGreaterEqual(canonical, 4)
        other = max((n for line, n in counts.items() if line != CANON), default=0)
        self.assertGreater(canonical, other)

    def test_signature_lives_in_romance_and_petting(self):
        self.assertIn(CANON, self.engine.categories["romance"])
        self.assertIn(CANON, self.engine.categories["petted"])

    def test_throw_reactions_exist(self):
        self.assertIn("thrown_away", self.engine.categories)
        self.assertIn("return_from_throw", self.engine.categories)
        self.assertTrue(self.engine.categories["thrown_away"])
        self.assertTrue(self.engine.categories["return_from_throw"])


if __name__ == "__main__":
    unittest.main()
