import unittest
from unittest.mock import patch

from aregagochi.core import content
from aregagochi.core.visits import Director


class ContentTests(unittest.TestCase):
    def test_packaged_content(self):
        self.assertEqual(list(content.issues()), [])
        self.assertGreaterEqual(len(content.jokes()), 80)

    def test_edit_invalid_and_duplicate_jokes(self):
        with patch.object(content, "read", return_value="Один|Два|Три\nОдин|Два|Три\n|\nне так"):
            self.assertEqual(content.jokes(), [("Один", "Два", "Три")])
        with patch.object(content, "read", return_value=""):
            self.assertTrue(content.jokes())

    def test_invalid_structure_has_fallback(self):
        with patch.object(content, "TEXT", {"acts":{"game": [None]}}):
            self.assertTrue(content.scripts("acts", ("game",), True)["game"][0][0])
        with patch.object(content, "read", return_value="oops"):
            self.assertEqual(len(list(content.catalogue())), 200)
            self.assertTrue(list(content.issues()))

    def test_report_mistimed_and_missing_acts(self):
        acts = dict(content.TEXT["acts"], mob=[["no pause"]])
        del acts["check"]
        with patch.dict(content.TEXT, {"acts": acts}):
            errors = " ".join(content.issues())
            self.assertIn("acts.mob", errors)
            self.assertIn("acts.check", errors)

    def test_jokes_do_not_repeat(self):
        d = Director()
        seen = set()
        for _ in range(len(d.jokes)):
            d.start("joke", 12)
            self.assertNotIn(d.script[:2], seen)
            seen.add(d.script[:2])
