import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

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

    def test_absence_blocks_all_scenes_and_returns_quietly(self):
        from aregagochi.core.context import Signals
        import time
        now = time.monotonic()
        self.control.sense(Signals(idle=300), now)
        self.assertIsNone(self.player.director.kind)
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

    def test_absence_removes_bubble_before_waking(self):
        from aregagochi.core.context import Signals
        self.control.d.start("check", 14)
        self.control.update(.6, False)
        self.assertTrue(self.scene.bubble.visible)
        self.control.sense(Signals(idle=300), 1)
        self.assertFalse(self.scene.bubble.visible)
        self.control.sense(Signals(), 2)
        self.assertFalse(self.scene.bubble.visible)
        self.assertTrue(self.scene.invisible)
        self.assertIsNone(self.control.d.kind)

    def test_shutdown_during_fullscreen_is_silent(self):
        from aregagochi.core.context import Signals
        self.control.sense(Signals(fullscreen=True), 1)
        self.send("shutdown")
        self.assertTrue(self.scene.invisible)
        self.assertTrue(self.scene.exit_requested)

    def test_privacy_change_cancels_browser_line(self):
        from aregagochi.core.context import Signals
        self.send("scene", "browser")
        self.control.update(2., False)
        self.assertTrue(self.scene.bubble.visible)
        self.control.sense(Signals(app="browser", sharing=True), 5)
        self.assertFalse(self.scene.bubble.visible)
        self.assertNotEqual(self.control.d.kind, "browser")

    def test_third_throw_returns_in_helmet(self):
        for expected in ("045", "045", "helmet"):
            self.scene._leave_screen()
            self.control.update(16, False)
            self.assertEqual(self.control.d.kind, expected)
        self.assertEqual(self.scene.throw_streak, 0)

    def test_affection_does_not_force_an_early_visit(self):
        for _ in range(3):
            self.scene._petted()
        self.assertEqual(self.control.d.kind, "045")
        self.assertEqual(self.control.select(14, False), "tea")
        self.assertEqual(self.scene.pet_streak, 0)
        from aregagochi.core.content import pairs
        self.control.d.start("tea", 14)
        self.assertIn(self.control.d.script, pairs("thanks"))
        self.control.d.start("tea", 14)
        self.assertNotIn(self.control.d.script, pairs("thanks"))

    def test_broken_settings_do_not_break_playback(self):
        self.db.put("settings", {"speed": 0, "idle_minutes": "soon", "clones": [],
                                  "duration": float("nan"), "sound": True, "rarity": [1]})
        self.db.put("weights", ["wrong type"])
        self.send("scene", "joke")
        self.assertEqual(self.control.d.settings, dict(DEFAULTS, sound=True))
        self.assertEqual(self.control.overrides, {})
        self.assertEqual(self.control.d.kind, "joke")

    def test_shock_cooldown_shared_by_numbered_and_extra_scenes(self):
        from aregagochi.core.control import shock_ready
        now = 1680000000
        stats = {"glitch": (1, now-1)}
        self.assertFalse(shock_ready(now, stats))
        pool = weights(now, 14, stats, [], DEFAULTS, {})
        self.assertNotIn("files", pool)
        self.assertNotIn("bsod", pool)
        self.assertTrue(shock_ready(now+1000, stats))

    def test_follow_up_requires_recent_finish_and_eligible_scene(self):
        from unittest.mock import patch
        from aregagochi.core.content import pairs
        import time
        c=self.control
        c.recent=["042"]
        c.stats={"042":(1,time.time()-20)}
        with patch.object(c.d.rng,"random",return_value=.1):
            self.assertEqual(c.select(14,False),"041")
            c.d.start("041",14)
            self.assertIn(c.d.script,pairs("042>041"))
            c.d.start("041",14)
            self.assertNotIn(c.d.script,pairs("042>041"))
            c.overrides["041"]=0
            self.assertNotEqual(c.select(14,False),"041")
            c.overrides.clear()
            c.stats["042"]=(1,time.time()-2701)
            c.select(14,False)
            self.assertIsNone(c.d.callback)

    def test_slap_cancels_reward_and_a_gentle_touch_reconciles(self):
        s=self.scene
        for _ in range(3):
            s._petted()
        s._on_slap()
        self.assertEqual(s.pet_streak,0)
        s._petted()
        self.assertEqual(s.anger_until,s.anim)
        self.assertIn(s.bubble.text,s.sass.categories["truce"])
        s._petted()
        self.assertIn(s.bubble.text,s.sass.categories["petted_again"])
        s.last_pet_at-=901
        s._petted()
        self.assertEqual(s.pet_streak,1)


class TrayLifecycle(unittest.TestCase):
    def test_parent_wait_does_not_block_restart(self):
        from aregagochi.ui.tray import Tray
        tray = object.__new__(Tray)
        tray.restart_pid = 42
        tray.quitting = False
        calls = Mock()
        tray._launch_pet = calls.launch
        with patch("os.getppid", return_value=42):
            tray.finish_restart(calls.lock)
            tray.finish_restart(calls.lock)
        calls.lock.release.assert_called_once()
        calls.launch.assert_called_once()

    def test_quit_cancels_pending_restart(self):
        from aregagochi.ui.tray import Tray
        tray = object.__new__(Tray)
        tray.restart_pid = 42
        tray.quitting = True
        tray._launch_pet = Mock()
        with patch("os.getppid", return_value=42):
            tray.finish_restart(Mock())
        tray._launch_pet.assert_not_called()
