import unittest
from aregagochi.core.behavior import BehaviorEngine, DIALOGUES


class EncounterTests(unittest.TestCase):
    def test_dialogue_waits_for_reader_then_departs(self):
        engine = BehaviorEngine()
        engine.due["scene"] = 0
        action, first = engine.tick(.1, 70, False, False, True)
        script = DIALOGUES[engine.history[-1]]
        self.assertEqual((action, first), ("speak", script[0]))
        for line in script[1:]:
            self.assertIsNone(engine.tick(15, 70, False, False, False))
            self.assertEqual(engine.tick(.1, 70, False, False, True), ("speak", line))
        self.assertEqual(engine.tick(.1, 70, False, False, True), ("depart", None))

    def test_cursor_reacts_once_per_approach(self):
        engine = BehaviorEngine()
        self.assertEqual(engine.tick(4, 70, True, False, True)[0], "speak")
        self.assertIsNone(engine.tick(.1, 70, True, False, True))
