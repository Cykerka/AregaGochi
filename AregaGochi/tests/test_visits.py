import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame

from aregagochi.core.visits import Director, NAMES, period, simulate
from aregagochi.platform.life import first_boot_visit
from aregagochi.platform.focus import foreground
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import VisitPlayer
from aregagochi.core.pet import Mood


class Visits(unittest.TestCase):
    def test_boot_restart_unlock_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for boot, expected in [("a", True), ("a", False), ("a", False), ("a", False), ("b", True)]:
                self.assertEqual(first_boot_visit(folder,boot), expected)

    def test_day(self):
        day = simulate()
        self.assertTrue(80 <= day["absent_percent"] <= 90)
        self.assertEqual(day["visits"]["greeting"], 1)
        self.assertEqual([period(i) for i in (0,5,8,12,17,22)], list(range(6)))

    def test_monitor_edges_sleep_and_busy(self):
        d = Director(random.Random(1))
        d.next_small = 0
        d.tick(1,13,busy=True)
        self.assertIsNone(d.kind)
        d.observe_monitor(True)
        d.tick(1,13,busy=True)
        self.assertEqual(d.kind,"monitor")
        d.observe_monitor(True)
        self.assertFalse(d.monitor)
        d.nap()
        d.tick(1799,13)
        self.assertIsNone(d.kind)
        d.tick(1,13)
        self.assertIsNotNone(d.kind)

    def test_rehearsal_signals(self):
        from aregagochi.core.visits import rehearse_events
        signals = ["boot","resume","unlock","restart","btop","btop","close-monitor","taskmgr"]
        result = rehearse_events(signals,2)
        self.assertEqual([kind for _,kind in result],
                         ["greeting",None,None,None,"monitor",None,None,"monitor"])

    @patch("sys.platform", "linux")
    def test_terminal_monitor_metadata(self):
        with patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE":"test"}), patch(
                "aregagochi.platform.focus.output",return_value='{"class":"terminal","pid":42,"fullscreen":2}'), patch(
                "aregagochi.platform.focus.terminal_monitor",return_value=True) as probe:
            self.assertEqual(foreground(), (False,True))
            probe.assert_called_once_with(42)

    def test_windows_taskmgr_metadata(self):
        import ctypes
        from unittest.mock import Mock
        api = Mock()
        api.user32.GetForegroundWindow.return_value = 100
        with patch("aregagochi.platform.focus.sys.platform","win32"), patch.object(ctypes,"windll",api,create=True), patch(
                "pygame.display.get_wm_info",return_value={}), patch("pygame.display.get_desktop_sizes",return_value=[(800,600)]), patch(
                "aregagochi.platform.focus.windows_image",return_value="taskmgr.exe"):
            self.assertEqual(foreground(),(False,True))

    def test_absence_skips_pet_and_renderer_and_hover_holds_the_line(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        surface = pygame.display.set_mode((800,440))
        with tempfile.TemporaryDirectory() as folder:
            scene = DesktopScene(save_dir=Path(folder))
            player = VisitPlayer(scene, 2)
            with patch.object(scene, "update") as pet_tick:
                for _ in range(400):
                    player.update(.5)
                pet_tick.assert_not_called()
                self.assertTrue(scene.invisible)
            player.director.start("joke",2)
            player.update(.01)
            player.update(3.)
            player.draw(surface)
            line = scene.bubble.text
            self.assertTrue(line)
            scene._mouse_pos = lambda: scene.bubble.rect.center
            player.update(25.)
            self.assertEqual(scene.bubble.text,line)
            self.assertEqual(player.director.index,1)
            scene._mouse_pos = lambda: (-100,-100)
            player.update(25.)
            self.assertFalse(scene.bubble.visible)

    def test_manual_drop_keeps_the_new_place_instead_of_teleporting_home(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((1280,720))
        with tempfile.TemporaryDirectory() as folder:
            scene = DesktopScene(save_dir=Path(folder))
            player = VisitPlayer(scene, 2)
            scene._mouse_pos = lambda: (-100,-100)
            player.director.start("joke",2)
            for _ in range(600):
                player.update(1/60)
                if player.director.beats[player.director.index][0] == "line" and 200 < scene.x < 1000:
                    break
            scene._mouse_pressed = lambda: (True, False, False)
            rect = scene._pet_rect()
            press = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
            scene.handle_event(press)
            self.assertEqual(scene.state, 2)  # STATE_DRAG
            moved = rect.center
            for _ in range(8):
                moved = (moved[0] + 60, moved[1] - 40)
                scene._mouse_pos = lambda m=moved: m
                scene.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=moved))
                player.update(1/60)
            scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=moved))
            scene._mouse_pressed = lambda: (False, False, False)
            landed_at = None
            for _ in range(240):
                player.update(1/60)
                if scene.state in (1, 0) and scene.y >= scene.floor_y() - 1:
                    landed_at = scene.x
                    break
            self.assertIsNotNone(landed_at)
            player.update(1/60)
            player.update(1/60)
            # Директор не тянет его назад в home: остаётся там, куда положили.
            self.assertAlmostEqual(scene.x, landed_at, delta=3.0)

    def test_all_scores_render_then_clear(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        surface = pygame.display.set_mode((800,440))
        with tempfile.TemporaryDirectory() as folder:
            scene = DesktopScene(save_dir=Path(folder))
            scene._mouse_pos = lambda: (-100,-100)
            player = VisitPlayer(scene,2)
            for name in NAMES:
                with self.subTest(scene=name):
                    d = player.director
                    d.start(name,2)
                    for phase, duration in d.beats:
                        player.update(.001)
                        player.draw(surface)
                        player.update(duration)
                    self.assertFalse(d.kind)
                    player.draw(surface)
                    self.assertTrue(scene.invisible)
                    self.assertFalse(pygame.surfarray.array2d(surface).any())
            scene.pet.mood = 2
            scene._on_slap()
            self.assertEqual(scene._expression_mood(),Mood.ANGRY)
            scene.anim += 100
            # Вспышка злости прошла: вечной красной морды нет, но низкое
            # настроение честно выглядит обидой, а не «всё хорошо».
            self.assertEqual(scene._expression_mood(),Mood.SAD)
            self.assertGreaterEqual(len(set(player.director.jokes)),50)
