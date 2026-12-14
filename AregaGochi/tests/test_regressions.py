import tempfile
import unittest
from pathlib import Path

import pygame

from aregagochi import config
from aregagochi.core.control import Store, weights, DEFAULTS
from aregagochi.core.conductor import Conductor
from aregagochi.core.savegame import load_full
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import VisitPlayer


class Interruptions(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800, 480))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scene = DesktopScene(save_dir=Path(tmp.name))
        self.player = VisitPlayer(self.scene, 14)
        self.db = Store(":memory:")
        self.addCleanup(self.db.db.close)
        self.control = Conductor(self.player, self.db)
        self.send("scene", "045")

    def send(self, action, value=None):
        self.db.send(action, value)
        self.control.poll(1, 60)
        self.control.update(.01, False)

    def test_menu_cannot_block_next_entrance(self):
        self.scene._open_menu((150, 120))
        self.send("kick")
        self.send("scene", "045")
        self.assertFalse(self.scene.menu_open)
        self.assertFalse(self.scene.invisible)

    def check_shutdown(self):
        self.db.send("shutdown")
        self.db.send("summon")
        self.control.poll(1, 60)
        for _ in range(60):
            self.player.update(.05)
        self.assertTrue(self.scene.exit_requested)

    def test_shutdown_after_throw(self):
        self.scene._leave_screen((10, 10))
        self.check_shutdown()

    def test_shutdown_after_slap(self):
        self.scene._storm_off()
        self.check_shutdown()

    def test_disabled_files(self):
        self.db.put("settings", {"pranks": False})
        self.send("scene", "files")
        self.assertNotEqual(self.player.director.kind, "files")
        self.assertNotIn("files", weights(1234567890, 14, {}, [], dict(DEFAULTS, pranks=False), {}))

    def test_corrupt_save(self):
        path = self.scene.save_dir / config.SAVE_FILE_NAME
        for value in ('[]', '{"pet": "hi"}', '{"scale": "nan"}'):
            path.write_text(value)
            self.assertIsNone(load_full(self.scene.save_dir))

    def test_absence_blocks_all_but_one_check_and_returns_quietly(self):
        from aregagochi.core.context import Signals
        import time
        now = time.monotonic()
        self.control.sense(Signals(idle=300), now)
        self.assertEqual(self.player.director.kind, "check")
        for i in range(100):
            self.control.sense(Signals(idle=301+i), now + i)
            self.control.update(.5, False)
        self.assertIsNone(self.player.director.kind)
        self.assertTrue(self.scene.invisible)
        self.assertTrue(self.control.blocked)
        self.control.sense(Signals(idle=0), now+120)
        self.assertFalse(self.control.blocked)
        self.assertGreater(self.control.attention.hold_until, now+120)

    def test_fullscreen_interrupts_without_returning_old_scene(self):
        from aregagochi.core.context import Signals
        self.control.sense(Signals(fullscreen=True, music=True, sharing=True), 0)
        self.assertTrue(self.scene.invisible)
        self.assertIsNone(self.player.director.kind)
        self.control.sense(Signals(), 3)
        self.assertIsNone(self.player.director.kind)

    def test_public_browser_is_discreet(self):
        d = self.player.director
        d.audience = True
        d.start("browser", 14)
        self.assertNotIn("порнуху", " ".join(d.script))
