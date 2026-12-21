import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

from aregagochi.core.conductor import Conductor
from aregagochi.core.context import Signals
from aregagochi.core.control import Store
from aregagochi.platform.overlay_frame import visible_bounds
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import VisitPlayer


class FirstLaunch(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((1280, 720))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.store = Store(self.folder / "control.sqlite3")
        self.addCleanup(self.store.db.close)

    def launch(self, greeting=True, desktop=True, signals=Signals()):
        scene = DesktopScene(save_dir=self.folder)
        scene._mouse_pos = lambda: (-1, -1)
        control = Conductor(VisitPlayer(scene, 14), self.store)
        control.boot(greeting, desktop)
        control.sense(signals, 0)
        control.update(.01, False)
        if control.d.blue_screen:
            control.player.draw(self.screen)
            control.presented()
        return control

    def test_full_frame_then_entrance_and_punchline(self):
        control = self.launch()
        player, d = control.player, control.d
        self.assertTrue(d.blue_screen)
        self.assertFalse(player.scene.bubble.visible)
        for size in ((1280, 720), (720, 1280), (2560, 1080)):
            frame = pygame.Surface(size)
            player.draw(frame)
            self.assertEqual(visible_bounds(frame), frame.get_rect())
            for x in (0, size[0]-1):
                for y in (0, size[1]-1):
                    self.assertEqual(frame.get_at((x, y))[:3], (0, 120, 215))
        control.update(3.4, False)
        self.assertEqual(d.beats[d.index][0], "enter")
        self.assertFalse(player.scene.bubble.visible)
        control.update(d.beats[d.index][1], False)
        player.draw(self.screen)
        self.assertEqual(player.scene.bubble.text, "Ха-ха-ха, поверил?")
        self.assertTrue(self.screen.get_rect().contains(player.scene.stage_rect))
        self.assertEqual(self.screen.get_at((0, 0))[:3], (0, 0, 0))
        while d.kind:
            control.update(d.beats[d.index][1], False)
        control.update(.1, False)
        self.assertTrue(player.scene.invisible)
        self.assertIn("bsod", control.stats)

    def test_input_cannot_skip_loading(self):
        player = self.launch(greeting=False).player
        for button in (1, 2, 3):
            player.director.start("intro", 14)
            player.update(.01)
            player.draw(self.screen)
            player.scene.handle_event(pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=button, pos=(1279, 0)))
            player.update(.01)
            self.assertFalse(player.scene.menu_open)
            player.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
            player.update(.1)
            self.assertTrue(player.director.blue_screen)
            player.update(player.director.beats[0][1])
            self.assertFalse(player.director.blue_screen)
            player.update(1.2)
            self.assertEqual(player.scene.bubble.text, "Ха-ха-ха, поверил?")

    def test_slow_start_and_first_paint_do_not_shorten_intro(self):
        from aregagochi.app import Game
        with patch("aregagochi.config.get_save_dir", return_value=self.folder):
            game = Game(windowed=True)
            game.preview_scene = "intro"
            game.clock = Mock()
            # 900 ms startup, 600 ms to paint, then 34 ms until the next frame.
            game.clock.tick.side_effect = [900, 600, 34]
            progress = []

            def capture(surface, fraction):
                progress.append(fraction)
                if len(progress) == 2:
                    game.stop()

            game.scene.mischief_stage.draw_intro = capture
            game.run()
            self.assertEqual(progress[0], 0.)
            self.assertAlmostEqual(progress[1], .034 / 3.4)

    def test_window_does_not_consume_intro_and_restart_does_not_repeat_it(self):
        self.assertFalse(self.launch(desktop=False).d.blue_screen)
        self.assertTrue(self.launch(greeting=False).d.blue_screen)
        self.assertIsNone(self.launch(greeting=False).d.kind)
        self.assertEqual(self.launch().d.kind, "greeting")

    def test_existing_profile_gets_intro_once_on_upgrade(self):
        self.store.put("opening", 0)
        self.store.put("intro_version", "2.2.2")
        self.assertTrue(self.launch().d.blue_screen)
        self.assertEqual(self.launch().d.kind, "greeting")

    def test_legacy_save_without_database(self):
        DesktopScene(save_dir=self.folder).save()
        self.assertTrue(self.launch().d.blue_screen)
        self.assertEqual(self.launch().d.kind, "greeting")

    def test_opt_out(self):
        self.store.put("settings", {"pranks": False})
        self.assertEqual(self.launch().d.kind, "greeting")

    def test_rehearsal_is_fullscreen_and_does_not_change_schedule(self):
        self.launch()
        control = self.launch(greeting=False)
        before = self.store.get("prank_days")
        from aregagochi.ui.hub import Hub
        control.poll(.5, 30)
        hub = Hub(self.store)
        hub.page = "Каталог"
        hub.selected = "bsod"
        hub.draw()
        next(fn for rect, fn in hub.hits if rect.collidepoint(620, 560))()
        self.screen = pygame.display.get_surface()
        control.poll(.5, 30)
        control.update(.1, False)
        control.player.draw(self.screen)
        self.assertTrue(control.d.blue_screen)
        self.assertEqual(visible_bounds(self.screen), self.screen.get_rect())
        control.presented()
        self.assertEqual(before, self.store.get("prank_days"))

    def test_count_active_dates_and_wait_for_safe_pause(self):
        self.launch()
        days = self.store.get("prank_days")
        self.assertIn(days, (2, 3))
        for i in range(days):
            with patch("time.strftime", return_value=f"2030-01-0{i+1}"):
                control = self.launch(False, signals=Signals(idle=1))
                control.sense(Signals(idle=2), 100)
                self.assertEqual(control.days_left, days-i-1)
        control.d.now = 150
        for sig in (Signals(app="editor", idle=15), Signals(sharing=True, idle=20),
                    Signals(music=True, idle=22), Signals(idle=1), Signals()):
            control.sense(sig, 200)
            self.assertFalse(control.d.blue_screen)
        # A reaction to screen sharing must finish before another scene starts.
        self.assertEqual(control.d.kind, "159")
        control.sense(Signals(idle=15), 250)
        self.assertEqual(control.d.kind, "159")
        while control.d.kind:
            control.update(control.d.beats[control.d.index][1], False)
        control.sense(Signals(idle=15), 300)
        self.assertTrue(control.d.blue_screen)
        control.presented()
        self.assertIn(self.store.get("prank_days"), (2, 3))
        control.sense(Signals(app="editor", idle=0), 301)
        self.assertFalse(control.d.blue_screen)

    def test_startup_respects_installer_and_removal(self):
        from aregagochi.platform import autostart
        with patch.object(autostart, "is_autostart", return_value=False), \
                patch.object(autostart, "set_autostart", return_value=True) as enable:
            autostart.configure_once(self.store, installer_managed=True)
            autostart.configure_once(self.store)
            enable.assert_not_called()
            self.store.put("autostart_configured", False)
            autostart.configure_once(self.store)
            autostart.configure_once(self.store)
            enable.assert_called_once_with(True)

    def test_fullscreen_game_cancels_intro(self):
        control = self.launch(signals=Signals(fullscreen=True))
        self.assertTrue(control.blocked)
        self.assertTrue(self.launch().d.blue_screen)
        self.assertIsNone(control.d.kind)
        self.assertTrue(control.player.scene.invisible)

    def test_existing_instance_opens_hub_without_error_dialog(self):
        from unittest.mock import patch
        from aregagochi.app import main
        import aregagochi.core.conductor as conductor
        with patch.object(conductor, "Instance", side_effect=RuntimeError("Арыг уже запущен. Управление: --hub")), \
                patch("aregagochi.ui.hub.main") as hub, \
                patch("aregagochi.app.show_error") as error:
            main([])
            hub.assert_called_once_with()
            error.assert_not_called()
