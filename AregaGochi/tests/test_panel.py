"""Панель кнопок: показывается/прячется, клики возвращают действия, подменю «Ещё».
И стойкость игрового цикла: ошибка в кадре пишется в лог, а игра продолжает работать.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
    HAVE_PYGAME = True
except ImportError:
    HAVE_PYGAME = False

from aregagochi import config

W, H = 1280, 720
FLOOR = H - 10


def ev(kind, **attrs):
    return pygame.event.Event(kind, **attrs)


def _click(panel, pos, size=(W, H), floor=FLOOR):
    """Нажать и отпустить в одной точке. Возвращает действие (или None)."""
    panel.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=pos), size, floor)
    consumed, action = panel.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=pos), size, floor)
    return action


def _show_fully(panel):
    for _ in range(30):
        panel.update(0.1, True)


@unittest.skipUnless(HAVE_PYGAME, "нужен pygame: pip install -r requirements.txt")
class ControlPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((W, H))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        controls = mock.patch.object(config, "SHOW_CONTROLS", True)
        controls.start()
        self.addCleanup(controls.stop)
        dev = mock.patch.object(config, "DEV_MODE", True)
        dev.start()
        self.addCleanup(dev.stop)
        from aregagochi.ui.panel import ControlPanel

        self.platform = mock.Mock()
        self.platform.is_autostart.return_value = False
        self.panel = ControlPanel(self.platform)
        self.panel.first_seconds = 0.0   # сразу после запуска панель видна 8 с — не мешает тестам

    def test_hidden_at_start_then_shows(self):
        self.assertEqual(self.panel.show_t, 0.0)
        self.assertFalse(self.panel.visible)
        self.panel.update(0.5, True)
        self.assertGreater(self.panel.show_t, 0.0)

    def test_tab_toggles_pin_and_shows_panel(self):
        """Ялычек внизу слева всегда виден: клик закрепляет панель, второй клик — отпускает."""
        from aregagochi.ui import panel as panel_mod

        self.assertEqual(self.panel.show_t, 0.0)
        self.panel.layout((W, H), FLOOR)
        tab = self.panel.tab_rect
        self.assertEqual(tab.size, (panel_mod.TAB, panel_mod.TAB))
        self.assertEqual(tab.bottom, FLOOR - 8)
        self.assertIsNone(_click(self.panel, tab.center))
        self.assertTrue(self.panel.pinned)
        _show_fully(self.panel)
        self.assertEqual(self.panel.show_t, 1.0)
        # Закреплена: не прячется, даже когда причин показывать нет
        for _ in range(60):
            self.panel.update(0.1, False)
        self.assertEqual(self.panel.show_t, 1.0)
        self.assertIsNone(_click(self.panel, tab.center))
        self.assertFalse(self.panel.pinned)
        for _ in range(60):
            self.panel.update(0.1, False)
        self.assertEqual(self.panel.show_t, 0.0)

    def test_butter_button_exists(self):
        from aregagochi.ui.panel import BUTTONS, LABELS

        self.assertIn("butter", BUTTONS)
        self.assertEqual(LABELS["butter"], "Достать масло")
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        rect = dict(self.panel._btn_rects)["butter"]
        self.assertEqual(_click(self.panel, rect.center), "butter")
        self.assertTrue(self.panel.visible)

    def test_layout_buttons_inside_panel(self):
        from aregagochi.ui.panel import BUTTONS

        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        self.assertEqual(self.panel.show_t, 1.0)
        self.assertEqual(len(self.panel._btn_rects), sum(1 for b in BUTTONS if b != "|"))
        for name, rect in self.panel._btn_rects:
            self.assertTrue(self.panel.rect.contains(rect), name)
        self.assertEqual(self.panel.rect.bottom, FLOOR - 4)

    def test_hides_after_delay_without_reason(self):
        _show_fully(self.panel)
        for _ in range(int((config.PANEL_HIDE_DELAY + 1.0) * 10)):
            self.panel.update(0.1, False)
        self.assertEqual(self.panel.show_t, 0.0)

    def test_click_feed_returns_action(self):
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        rect = dict(self.panel._btn_rects)["feed"]
        self.assertEqual(_click(self.panel, rect.center), "feed")

    def test_click_miss_returns_nothing_and_not_consumed(self):
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        consumed, action = self.panel.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)), (W, H), FLOOR)
        self.assertFalse(consumed)
        self.assertIsNone(action)

    def test_click_while_hidden_is_ignored(self):
        rect_center = (W // 2, FLOOR - 30)
        consumed, action = self.panel.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect_center), (W, H), FLOOR)
        self.assertFalse(consumed)
        self.assertIsNone(action)

    def test_release_outside_button_cancels(self):
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        rect = dict(self.panel._btn_rects)["feed"]
        self.panel.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center), (W, H), FLOOR)
        consumed, action = self.panel.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=(5, 5)), (W, H), FLOOR)
        self.assertTrue(consumed)
        self.assertIsNone(action)

    def test_more_opens_submenu_and_reset_closes_it(self):
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        more = dict(self.panel._btn_rects)["more"]
        self.assertEqual(_click(self.panel, more.center), None)
        self.assertTrue(self.panel.sub_open)
        self.assertEqual(len(self.panel._sub_rects), 3)
        for item, rect in self.panel._sub_rects:
            self.assertTrue(self.panel.sub_rect.contains(rect), item)
        reset = dict(self.panel._sub_rects)["reset"]
        self.assertEqual(_click(self.panel, reset.center), "reset")
        self.assertFalse(self.panel.sub_open)

    def test_submenu_labels_follow_autostart(self):
        self.assertEqual(self.panel.sub_label("autostart"), "С Windows: выкл")
        self.platform.is_autostart.return_value = True
        self.assertEqual(self.panel.sub_label("autostart"), "С Windows: вкл")
        self.assertEqual(self.panel.sub_label("reset"), "Новый Арыг")
        self.assertEqual(self.panel.sub_label("exit"), "Выход")

    def test_right_click_is_not_consumed(self):
        _show_fully(self.panel)
        self.panel.layout((W, H), FLOOR)
        rect = dict(self.panel._btn_rects)["feed"]
        consumed, action = self.panel.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=rect.center), (W, H), FLOOR)
        self.assertFalse(consumed)
        self.assertIsNone(action)

    def test_draw_runs(self):
        from aregagochi.core.pet import Aryug

        _show_fully(self.panel)
        surface = pygame.display.get_surface()
        self.panel.sub_open = True
        self.panel.draw(surface, Aryug(), 1.0, (W, H), FLOOR)
        self.assertNotEqual(surface.get_at((W // 2, FLOOR - 40))[:3], (0, 0, 0))  # плашка нарисована

    def test_scene_panel_click_feeds_pet(self):
        from aregagochi.ui.desktop_scene import DesktopScene

        with tempfile.TemporaryDirectory() as tmp:
            scene = DesktopScene(exit_cb=lambda: None, menu_cb=lambda p: None, save_dir=Path(tmp))
            scene.invisible = False
            scene.vanish_remaining = 0.0
            scene.vanish_timer = 10_000.0
            _show_fully(scene.panel)
            scene.pet.hunger = 30.0
            scene.panel.layout((W, H), scene.floor_y())
            rect = dict(scene.panel._btn_rects)["feed"]
            scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
            self.assertEqual(scene.pet.hunger, 30.0 + config.FEED_HUNGER)

    def test_scene_panel_exit_calls_callback(self):
        from aregagochi.ui.desktop_scene import DesktopScene

        calls = []
        with tempfile.TemporaryDirectory() as tmp:
            scene = DesktopScene(exit_cb=lambda: calls.append(True), menu_cb=lambda p: None, save_dir=Path(tmp))
            _show_fully(scene.panel)
            scene._do_panel_action("exit")
            self.assertEqual(calls, [True])


@unittest.skipUnless(HAVE_PYGAME, "нужен pygame: pip install -r requirements.txt")
class GameResilienceTests(unittest.TestCase):
    """Ошибка в кадре не должна закрывать игру — пишем в лог и продолжаем."""

    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(config.WINDOW_SIZE)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    class CountingScene:
        """Счётчик кадров с save(): реальное поведение update задаётся в тесте."""

        def __init__(self):
            self.saved = False

        def handle_event(self, event):
            pass

        def update(self, dt):
            pass

        def draw(self, surface):
            pass

        def save(self):
            self.saved = True

    def test_loop_survives_frame_error_and_logs_it(self):
        from aregagochi.app import Game, log_info

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("aregagochi.config.get_save_dir", return_value=Path(tmp)):
                game = Game(windowed=True)
                scene = self.CountingScene()
                state = {"frames": 0}

                def update(dt):
                    state["frames"] += 1
                    if state["frames"] <= 2:
                        raise RuntimeError("тестовая ошибка кадра")
                    if state["frames"] >= 6:
                        game.stop()

                scene.update = update
                game.scene = scene
                # «старт» в лог пишет main() перед созданием игры — здесь имитируем это,
                # иначе тест требовал строку, которую в этом сценарии никто не пишет.
                log_info("старт")
                game.run()

                self.assertEqual(game.errors, 2)
                self.assertEqual(state["frames"], 6)
                self.assertTrue(scene.saved)
                log = (Path(tmp) / "errors.log").read_text(encoding="utf-8")
                self.assertIn("тестовая ошибка кадра", log)
                self.assertIn("кадр #", log)
                self.assertIn("старт", log)

    def test_main_shows_error_box_instead_of_silent_exit(self):
        from aregagochi import app

        shown = {}
        with mock.patch("aregagochi.app.Game", side_effect=RuntimeError("боом")), \
             mock.patch("aregagochi.app.show_error", side_effect=lambda text: shown.setdefault("text", text)), \
             mock.patch("aregagochi.config.get_save_dir", return_value=Path(tempfile.gettempdir())):
            app.main([])
        self.assertIn("боом", shown["text"])


if __name__ == "__main__":
    unittest.main()
