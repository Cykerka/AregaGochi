import ctypes
import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pygame

from aregagochi.core.conductor import Conductor
from aregagochi.core.context import Attention, Signals, classify
from aregagochi.core.control import DEFAULTS, Store
from aregagochi.core.reactions import GAMES, LEGACY, PHASES, PROFILES, load_profiles
from aregagochi.core.visits import ACTS, Director
from aregagochi.platform.focus import Departures, focused_window
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import VisitPlayer


class Profiles(unittest.TestCase):
    def test_known_classes_and_steam_ids(self):
        for key, values in {
            "browser": ("firefox", "Google-chrome", "chrome.exe"),
            "resolve": ("resolve", "DaVinci Resolve.exe"),
            "terminal": ("kitty", "foot", "com.mitchellh.ghostty"),
            "steam": ("Steam.exe", "steamwebhelper"),
            "deep_rock": ("steam_app_548430", "FSD-Win64-Shipping.exe"),
            "atomic_heart": ("steam_app_668580", "AtomicHeart-Win64-Shipping.exe"),
            "terraria": ("Terraria.exe", "Terraria.bin.x86_64", "steam_app_105600", "tModLoader"),
            "cs2": ("cs2.exe", "cs2_linux64", "Counter-Strike 2", "steam_app_730"),
            "dota2": ("dota2.exe", "Dota 2", "steam_app_570"),
            "muck": ("steam_app_1625450", "Muck.exe"),
            "minecraft": ("Minecraft 1.21.1", "Minecraft.Windows.exe"),
            "xmcl": ("xmcl", "MinecraftLauncher.exe"),
            "roblox": ("org.vinegarhq.Sober", "RobloxPlayerBeta.exe"),
            "folders": ("org.gnome.Nautilus", "explorer.exe"),
            "telegram": ("com.ayugram.desktop", "telegram.exe"),
            "other": ("unresolved", "never-heard-of-it.exe", "Javaw.exe"),
            "": ("", "aryg.exe"),
        }.items():
            for value in values:
                self.assertEqual(classify(value), key, value)
        self.assertTrue({"muck", "deep_rock", "atomic_heart", "minecraft", "roblox"} <= GAMES)
        self.assertNotIn("steam", GAMES)

    def test_decks_exhaust_and_privacy_changes(self):
        d = Director(random.Random(19))
        for key, p in PROFILES.items():
            for phase in PHASES:
                size = len(p.scripts[phase])
                if key in LEGACY and phase == "open":
                    size += len(ACTS[key])
                    if key == "browser":
                        size += len(ACTS["tabs"])
                scripts = []
                animation = None
                for _ in range(2 * size):
                    d.start(key, 16, phase)
                    scripts.append(d.script)
                    self.assertNotEqual(animation, d.animation, (key, phase))
                    animation = d.animation
                    if key in GAMES and phase != "close":
                        self.assertEqual(len(d.script), 1)
                        self.assertLess(sum(t for _, t in d.beats), 4)
                self.assertEqual(len(set(scripts[:size])), size, key)
                self.assertEqual(set(scripts[:size]), set(scripts[size:]), key)
                self.assertNotEqual(scripts[size - 1], scripts[size], key)
        for audience in (False, True):
            d.audience = audience
            d.settings["profanity"] = audience
            for _ in range(50):
                d.start("browser", 16)
                self.assertNotIn(d.script, ACTS["browser"])
        d.start("joke", 14)
        self.assertEqual(d.animation, "legacy")
        self.assertFalse(d.reaction_app)

    def test_bad_custom_profiles(self):
        errors = []
        value = {
            "note": {},
            "custom": {"match": ["*"], "close": []},
            "broken": {"match": ["game"], "open": [["missing", "oops"]]},
            "other": {"match": [None]},
            "third": {"use": 1, "open": ["text"]},
        }
        self.assertFalse(load_profiles(json.dumps(value), errors))
        self.assertTrue(errors)


class Sensors(unittest.TestCase):
    @patch("sys.platform", "linux")
    @patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE": "fake"})
    @patch("aregagochi.platform.focus.output")
    def test_hypr_title_matching_only_with_opt_in(self, output):
        def window(app, title):
            output.return_value = json.dumps({"class": app, "title": title, "pid": 11})

        window("firefox", "Ничего личного • HDrezka")
        self.assertEqual(focused_window(), ("browser", False, 11))
        self.assertEqual(focused_window(cinema_titles=True), ("cinema", False, 11))
        window("firefox", "notHDrezka")
        self.assertEqual(focused_window(cinema_titles=True)[0], "browser")
        window("glfw-application", "Minecraft 1.21")
        self.assertEqual(focused_window()[0], "minecraft")
        window("blender", "HDrezka")
        self.assertEqual(focused_window(cinema_titles=True)[0], "blender")

    @patch("sys.platform", "linux")
    @patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE": "", "DISPLAY": ":999"})
    @patch("aregagochi.platform.focus.output")
    def test_x11_metadata(self, output):
        props = 'WM_CLASS(STRING) = "firefox", "Firefox"\n_NET_WM_PID(CARDINAL) = 11'
        output.side_effect = ("active 0x42", props)
        self.assertEqual(focused_window(), ("browser", False, 11))
        output.side_effect = ("active 0x42", props, 'NAME = "HD Rezka"')
        self.assertEqual(focused_window(cinema_titles=True), ("cinema", False, 11))
        output.side_effect = ("active 0x42", props.replace("Firefox", "GLFW-Application").replace("firefox", "java"),
                              'NAME = "Minecraft 1.21"')
        self.assertEqual(focused_window(), ("minecraft", False, 11))

    @patch("sys.platform", "win32")
    @patch("aregagochi.platform.focus.windows_image", return_value="chrome.exe")
    def test_windows_title_probe(self, image):
        api = Mock()
        api.user32.GetForegroundWindow.return_value = 124
        def set_title(hwnd, buf, n):
            buf.value = "HDRezka"
            return len(buf.value)
        api.user32.GetWindowTextW.side_effect = set_title
        with patch.object(ctypes, "windll", api, create=True):
            self.assertEqual(focused_window((1, [])), ("browser", False, 124))
            api.user32.GetWindowTextW.assert_not_called()
            self.assertEqual(focused_window((1, []), True), ("cinema", False, 124))

    @patch("aregagochi.platform.focus.closed")
    def test_alt_tab_is_not_close(self, closed):
        closed.return_value = False
        seen = Departures()
        self.assertFalse(seen.sample("browser", 12, 0))
        self.assertFalse(seen.sample("editor", 13, 1))
        self.assertFalse(seen.sample("editor", 13, 10))
        closed.return_value = True
        self.assertEqual(seen.sample("editor", 13, 11), "browser")
        self.assertFalse(seen.sample("editor", 13, 12))
        self.assertFalse(seen.sample("browser", 12, 60))

    @patch("aregagochi.platform.focus.closed")
    def test_game_keeps_installation_paused_across_alt_tab(self, closed):
        seen = Departures()
        closed.return_value = False
        seen.sample("cs2", 42, 1)
        seen.sample("editor", 24, 500)
        self.assertTrue(seen.playing)
        sig = Signals(app="editor", playing=seen.playing)
        self.assertTrue(sig.defer_install)
        policy = Attention()
        self.assertIsNone(policy.observe(sig, DEFAULTS, 500))
        self.assertNotEqual(policy.mode, "normal")
        closed.return_value = True
        self.assertEqual(seen.sample("editor", 24, 501), "cs2")
        self.assertFalse(seen.playing)
        self.assertFalse(Signals(app="editor").defer_install)

    @patch("sys.platform", "win32")
    @patch("aregagochi.platform.focus.windows_image", return_value="javaw.exe")
    def test_glfw_minecraft_only(self, image):
        api = Mock()
        api.user32.GetForegroundWindow.return_value = 124
        api.user32.GetClassNameW.side_effect = lambda h, b, n: setattr(b, "value", "GLFW30")
        with patch.object(ctypes, "windll", api, create=True):
            for title, key in (("Minecraft 1.21", "minecraft"), ("Editor", "other")):
                def fill(hwnd, buf, length, text=title):
                    buf.value = text
                    return len(text)
                api.user32.GetWindowTextW.side_effect = fill
                self.assertEqual(focused_window((1, [])), (key, False, 124))

    def test_specific_fullscreen_games_get_one_line(self):
        for key in ("minecraft", "roblox", "terraria", "dota2", "cs2"):
            policy = Attention()
            policy.observe(Signals(), DEFAULTS, 0)
            sig = Signals(app=key, fullscreen=True, playing=True)
            self.assertEqual(policy.observe(sig, DEFAULTS, 5), key)
            self.assertEqual(policy.mode, "game")
            self.assertIsNone(policy.observe(sig, DEFAULTS, 905))
            self.assertTrue(sig.defer_install)

    def test_use_close_and_hold(self):
        policy = Attention()
        self.assertIsNone(policy.observe(Signals(app="discord"), DEFAULTS, 0))
        self.assertEqual(policy.observe(Signals(app="discord"), DEFAULTS, 2), "discord")
        self.assertEqual(policy.phase, "open")
        self.assertEqual(policy.observe(Signals(app="discord"), DEFAULTS, 722), "discord")
        self.assertEqual(policy.phase, "use")
        self.assertIsNone(policy.observe(Signals(app="discord"), DEFAULTS, 724))
        self.assertEqual(policy.observe(Signals(closed="discord"), DEFAULTS, 944), "discord")
        self.assertEqual(policy.phase, "close")
        self.assertIsNone(policy.observe(Signals(closed="discord"), DEFAULTS, 944.5))

    def test_game_is_quiet_during_play(self):
        policy = Attention()
        policy.observe(Signals(), DEFAULTS, 0)
        game = Signals(app="deep_rock")
        self.assertEqual(policy.observe(game, DEFAULTS, 5), "deep_rock")
        self.assertIsNone(policy.observe(game, DEFAULTS, 720))
        self.assertIsNone(policy.observe(game, DEFAULTS, 1600))
        policy.observe(Signals(), DEFAULTS, 1640)
        self.assertEqual(policy.observe(game, DEFAULTS, 1690), "deep_rock")
        self.assertEqual(policy.phase, "use")
        self.assertIsNone(policy.observe(Signals(closed="deep_rock"), DEFAULTS, 2100))
        self.assertEqual(policy.observe(Signals(), DEFAULTS, 2116), "deep_rock")
        self.assertEqual(policy.phase, "close")
        self.assertIsNone(policy.observe(game, dict(DEFAULTS, apps=False), 4000))
        self.assertIsNone(policy.observe(game, dict(DEFAULTS, audience="quiet"), 6000))


class Integration(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800, 480))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scene = DesktopScene(save_dir=Path(tmp.name))
        self.store = Store(":memory:")
        self.addCleanup(self.store.db.close)
        self.control = Conductor(VisitPlayer(self.scene, 14), self.store)

    def test_game_interrupts_app_then_close_after_grace(self):
        c = self.control
        c.sense(Signals(app="browser"), 1)
        c.sense(Signals(app="browser"), 4)
        self.assertEqual(c.d.kind, "browser")
        c.sense(Signals(app="minecraft"), 6)
        self.assertEqual((c.d.kind, c.d.reaction_app), ("game", "minecraft"))
        playing = Signals(app="minecraft", fullscreen=True)
        c.sense(playing, 7)
        self.assertFalse(c.blocked)
        self.assertEqual(c.d.kind, "game")
        for frame in range(120):
            c.update(.05, False)
            if frame % 10 == 0:
                c.sense(playing, 7 + frame * .05)
        self.assertTrue(self.scene.invisible)
        self.assertTrue(c.blocked)
        self.assertIsNone(c.d.kind)
        c.sense(Signals(closed="minecraft"), 200)
        self.assertIsNone(c.d.kind)
        c.sense(Signals(), 217)
        self.assertEqual((c.d.kind, c.d.reaction_phase), ("app", "close"))

    def test_settings_and_scale_survive_restart(self):
        c = self.control
        self.assertFalse(c.d.settings["cinema_titles"])
        self.store.put("settings", {"cinema_titles": True})
        self.store.send("scale", 1)
        self.store.send("scene", "browser")
        c.poll(1, 60)
        self.assertEqual(self.store.get("status")["scale"], self.scene.pixel_k)
        d = Conductor(VisitPlayer(self.scene, 14), self.store).d
        self.assertTrue(d.settings["cinema_titles"])
        d.start("browser", 14)
        self.assertNotEqual(c.d.script, d.script)
