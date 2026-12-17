import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
from contextlib import ExitStack
import tempfile
import unittest
import time
from pathlib import Path
from unittest.mock import patch

import pygame
from aregagochi.core.catalog import EVENTS, BY_NUMBER, WARDROBE
from aregagochi.core.control import Store, DEFAULTS, weights
from aregagochi.core.conductor import Conductor
from aregagochi.core.tour import simulate_tour
from aregagochi.ui.hub import Hub,PAGES
from aregagochi.ui.chaos import icon
from aregagochi.ui.visit_player import VisitPlayer
from aregagochi.ui.desktop_scene import STATE_PAUSE, DesktopScene

class ChaosTests(unittest.TestCase):
    def test_catalog_assets_and_cancel_every_score(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        screen=pygame.display.set_mode((800,480))
        with tempfile.TemporaryDirectory() as tmp:
            scene=DesktopScene(save_dir=Path(tmp))
            scene._mouse_pos=lambda:(-100,-100)
            player=VisitPlayer(scene,14)
            store=Store(":memory:")
            self.addCleanup(store.db.close)
            control=Conductor(player,store)
            self.assertEqual(sorted(BY_NUMBER),list(range(1,201)))
            for key,e in EVENTS.items():
                with self.subTest(key=key):
                    self.assertTrue(icon(e.icon).get_bounding_rect().width)
                    d=player.director
                    d.start(key,14)
                    self.assertTrue(d.script or "legacy" in [b for b,_ in d.beats])
                    for phase,length in d.beats:
                        player.update(.001)
                        player.update(length*.4)
                        player.draw(screen)
                        player.update(length*.6)
                    self.assertIsNone(d.kind)
                    self.assertTrue(scene.invisible)
                    d.start(key,2)
                    player.update(.01)
                    control.cancel()
                    player.draw(screen)
                    self.assertFalse(pygame.surfarray.array2d(screen).any())
                    self.assertFalse(scene.bubble.visible)
                    self.assertIsNone(scene.mischief.kind)
                    self.assertEqual(scene.spin,0)

    def test_summon_stops_slap_storm_and_resets_pose(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800,480))
        with tempfile.TemporaryDirectory() as tmp:
            scene=DesktopScene(save_dir=Path(tmp))
            player=VisitPlayer(scene,14)
            store=Store(":memory:")
            self.addCleanup(store.db.close)
            control=Conductor(player,store)
            scene._on_slap()
            scene._storm_off()
            self.assertTrue(scene.storming)
            control.cancel()
            self.assertFalse(scene.storming)
            self.assertFalse(scene.leaving_after_slap)
            self.assertEqual(scene.state,STATE_PAUSE)
            self.assertEqual(scene.throw_absence,0.)

    def test_persistent_cooldown_story_and_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            path=Path(tmp)/"test.db"
            db=Store(path)
            now=time.time()
            db.finish("strike",now-12,now,"night",12)
            db.put("settings",{"clones":4})
            db.db.close()
            db=Store(path)
            stack.callback(db.db.close)
            self.assertEqual(db.stats()["strike"],(1,now))
            self.assertEqual(db.settings()["clones"],4)
            pool=weights(now,14,db.stats(),[],DEFAULTS,{})
            self.assertNotIn("strike",pool)
            self.assertNotIn("068",pool)
            pool=weights(now+90000,14,db.stats(),["strike"],DEFAULTS,{})
            self.assertIn("068",pool)
            self.assertNotIn("strike",pool)
            self.assertFalse(weights(now,14,{},[],DEFAULTS,{k:0 for k in EVENTS}))
            denied={k:0 for k in EVENTS if k!="025"}
            self.assertIn("025",weights(now,14,{},["025"],DEFAULTS,denied))

    def test_hub_pages_and_command_channel(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            path=Path(tmp)/"control.sqlite3"
            writer,reader=Store(path),Store(path)
            stack.callback(writer.db.close)
            stack.callback(reader.db.close)
            hub=Hub(writer)
            hub.selected="025"
            for page in PAGES:
                hub.select_page(page)
                hub.draw()
                self.assertTrue(hub.hits)
            scene=DesktopScene(save_dir=Path(tmp))
            player=VisitPlayer(scene,14)
            control=Conductor(player,reader)
            hub.send("scene","025")
            control.poll(1,60)
            self.assertEqual(player.director.kind,"025")
            control.update(.02,False)
            hub.send("stop")
            control.poll(1,60)
            self.assertTrue(scene.invisible)
            self.assertFalse(writer.stats())
            hub.change("enabled",False)
            control.poll(1,60)
            self.assertFalse(control.d.settings["enabled"])
            self.assertFalse(reader.take())

    def test_mailbox_pause_resume_kick_summon(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800,440))
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            path=Path(tmp)/"control.sqlite3"
            writer,reader=Store(path),Store(path)
            stack.callback(writer.db.close)
            stack.callback(reader.db.close)
            scene=DesktopScene(save_dir=Path(tmp))
            player=VisitPlayer(scene,14)
            control=Conductor(player,reader)
            writer.send("pause")
            control.poll(1,60)
            self.assertFalse(control.d.settings["enabled"])
            writer.send("resume")
            control.poll(1,60)
            self.assertTrue(control.d.settings["enabled"])
            # Призыв отменяет перерыв после сильного броска.
            scene.throw_absence=8.0
            writer.send("summon")
            control.poll(1,60)
            self.assertEqual(scene.throw_absence,0)
            self.assertIsNotNone(control.d.kind)
            writer.send("kick")
            control.poll(1,60)
            self.assertTrue(scene.invisible)
            self.assertGreater(control.d.sleep_until,control.d.now)

    def test_wardrobe_click_at_half_size(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        store = Store(":memory:")
        self.addCleanup(store.db.close)
        hub = Hub(store)
        hub.window = pygame.display.set_mode((500, 400))
        hub.select_page("Гардероб")
        hub.draw()
        hub.present()
        rect = hub.viewport()
        for key, (area, _) in zip(WARDROBE, hub.hits[-len(WARDROBE):]):
            target = rect.x+area.centerx//2, rect.y+area.centery//2
            hub.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=target, button=1))
            self.assertEqual(store.settings()["costume"], key)

    def test_tour_uses_hub_configuration(self):
        quiet = simulate_tour(1, 1, options={"audience":"quiet"})
        self.assertEqual(quiet["events"], 0)
        public = simulate_tour(1, 1, options={"audience":"on"})
        self.assertGreater(public["events"], simulate_tour(1, 1)["events"])
        restricted = simulate_tour(1, 1, overrides={k:0 for k in EVENTS})
        self.assertEqual(restricted["events"], 1)  # greeting

    def test_tour(self):
        calm=simulate_tour(1,1,1.6)
        lively=simulate_tour(1,1,.6)
        self.assertLess(calm["events"],lively["events"])
        self.assertEqual(calm["repeats10"]+lively["repeats10"],0)
