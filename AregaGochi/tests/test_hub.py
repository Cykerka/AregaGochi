"""Offline checks for the control panel. No running desktop process is needed."""
import os
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

from aregagochi.core.control import Store, DEFAULTS
from aregagochi.ui.hub import Hub, PAGES, GROUPS, SIZE, CLOTHES, WARDROBE


class PanelTests(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)
        self.db = Store(":memory:")
        self.addCleanup(self.db.db.close)
        self.hub = Hub(self.db)

    def click(self, x, y):
        self.hub.draw()
        rect = self.hub.viewport()
        pos = (rect.x+round(x*rect.w/SIZE[0]), rect.y+round(y*rect.h/SIZE[1]))
        self.hub.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        self.hub.event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))

    def text(self, value):
        self.hub.event(pygame.event.Event(pygame.TEXTINPUT, text=value))

    def test_update_bar_for_local_and_desktop_transfers(self):
        h = self.hub
        h.update.busy = True
        h.update._progress(1048576, 4194304)
        with patch.object(h, "meter", wraps=h.meter) as meter:
            h.draw()
            self.assertIn((210, 654, 764, .25), [c.args[:4] for c in meter.call_args_list])
        h.update._progress(1048576, None)
        h.draw()
        h.update.busy = False
        status = dict(at=time.time(), pid=os.getpid(), download=[1048576, 2097152])
        self.db.put("status", status)
        h.refresh()
        with patch.object(h.update, "start") as start:
            self.click(549, 39)
            start.assert_not_called()
        self.db.put("status", dict(status, download=None, update_waiting=True))
        h.install_requested = time.time() - 120
        h.refresh()
        self.assertTrue(h.waiting)
        self.assertIsNotNone(h.install_requested)

    def test_older_pet_cannot_render_corner_prank(self):
        self.db.put("status", dict(at=time.time(), pid=os.getpid()))
        self.hub.refresh()
        with patch("aregagochi.ui.hub.subprocess.Popen") as spawn:
            self.hub.send("scene", "bsod")
            self.assertEqual(spawn.call_args.args[0][-3:], ["--desktop", "--scene", "bsod"])
        self.assertEqual(self.db.take(), [])

    def test_caption_uses_character_name(self):
        self.assertEqual(pygame.display.get_caption()[0], "Арыг · Пульт театра")

    def test_navigate_type_filter_cancel_rehearse(self):
        h = self.hub
        h.key(pygame.K_f, pygame.KMOD_CTRL)
        self.text("25")
        h.draw()
        self.assertEqual(h.selected, "025")
        h.key(pygame.K_RETURN, 0)
        h.key(pygame.K_RETURN, 0)
        self.assertEqual(self.db.take(), [("scene", "025")])
        h.key(pygame.K_f, pygame.KMOD_CTRL)
        self.text("Несуществующий заголовок")
        h.draw()
        self.assertIsNone(h.selected)
        h.key(pygame.K_ESCAPE, 0)
        self.assertEqual(h.query, "25")
        self.assertEqual(self.db.take(), [])
        self.click(900, 99)
        self.assertEqual(h.query, "")
        h.key(pygame.K_ESCAPE, 0)
        self.assertEqual(self.db.take(), [("stop", None)])

    def test_drag_and_keyboard_keep_selection_in_view(self):
        h = self.hub
        h.select_page("Каталог")
        self.click(549, 602)
        h.draw()
        pool = h.filtered()
        last_page = len(pool) - 12
        self.assertEqual(h.offset, last_page)
        self.assertEqual(h.selected, pool[last_page].id)
        h.key(pygame.K_UP, 0)
        h.draw()
        self.assertEqual(h.offset, last_page - 1)
        self.assertEqual(h.selected, pool[last_page - 1].id)

    def test_every_setting_exposed_and_all_buttons_inside_bounds(self):
        exposed = set().union(*GROUPS.values())
        self.assertFalse(set(DEFAULTS)-exposed-{"costume", "rarity", "audience"})
        self.assertTrue({f"rarity{i}" for i in range(5)} <= exposed)
        self.assertEqual(set(CLOTHES), set(WARDROBE))
        for page in PAGES:
            self.hub.select_page(page)
            for group in GROUPS if page == "Настройки" else [None]:
                if group:
                    self.hub.set_group(group)
                self.hub.draw()
                rects = [r for r, _ in self.hub.hits]
                for rect in rects:
                    self.assertTrue(self.hub.screen.get_rect().contains(rect), (page, group, rect))
                    self.assertEqual(len(rect.collidelistall(rects)), 1, (page, group, rect))

    def test_small_display_workspace_input_and_opt_in(self):
        with patch.object(pygame.display, "get_desktop_sizes", return_value=[(800, 600)]):
            self.hub = Hub(self.db)
        h = self.hub
        self.assertLess(h.window.get_width(), 800)
        self.assertLess(h.window.get_height(), 600)
        h.key(pygame.K_3, pygame.KMOD_CTRL)
        self.click(473, 99)
        self.assertFalse(h.settings["cinema_titles"])
        self.click(924, 213)
        self.assertTrue(self.db.settings()["cinema_titles"])
        self.click(270, 99)
        self.click(810, 547)
        self.text(" 1, 4, 7 ")
        h.key(pygame.K_RETURN, 0)
        self.assertEqual(self.db.settings()["workspace"], "1,4,7")
        self.click(810, 547)
        self.text("3")
        h.select_page("Главная")
        self.assertFalse(h.input)
        self.assertEqual(self.db.settings()["workspace"], "1,4,7")

    def test_persistent_controls_and_rehearsal_shortcuts(self):
        h = self.hub
        self.click(450, 558)
        self.click(260, 558)
        self.assertEqual(self.db.take(), [("scale", 1), ("scale", -1)])
        h.select_page("Режиссёрская")
        for i in range(4):
            self.click(250+i*193, 137)
        self.assertEqual(self.db.take(), [("scene", k) for k in ("cinema", "resolve", "browser", "minecraft")])
        h.adjust("volume", 1)
        h.adjust("frequency", -1)
        h.adjust("rarity1", 1)
        h.refresh()
        self.assertEqual(h.settings["volume"], .4)
        self.assertEqual(h.settings["frequency"], .9)
        self.assertEqual(h.settings["rarity"][1], 26)

    def test_birthday_roundtrip_and_invalid_input(self):
        h = self.hub
        h.select_page("Настройки")
        self.click(927, 99)
        self.click(810, 505)
        self.text("29.02")
        h.key(pygame.K_RETURN, 0)
        self.assertEqual(self.db.settings()["birthday"], "02-29")
        self.click(810, 505)
        self.assertEqual(h.buffer, "29.02")
        self.text("31.06")
        h.key(pygame.K_RETURN, 0)
        self.assertEqual(self.db.settings()["birthday"], "02-29")

    def test_hub_update_button_requires_separate_install_click(self):
        h = self.hub
        h.status = {"pid":os.getpid(), "at":time.time()}
        with patch.object(h.update, "start") as start:
            self.click(540, 40)
            start.assert_called_once()
        self.assertEqual(self.db.take(), [])
        h.update.ready = ("2.3.0", "url", "digest")
        with patch("aregagochi.updates.installed", return_value=True):
            self.click(540, 40)
            self.click(540, 40)
        self.assertEqual(self.db.take(), [("install_update", "2.3.0")])

    def test_shutdown_cancels_pending_restart(self):
        self.hub.status = {"pid": os.getpid(), "at": time.time()}
        self.hub.send("restart")
        self.assertIsNotNone(self.hub.pending_launch)
        self.hub.send("toggle")
        self.assertIsNone(self.hub.pending_launch)
