import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from aregagochi.core.context import Attention, Signals, classify
from aregagochi.core.control import DEFAULTS
from aregagochi.platform.activity import IdleNotifications, CastEvents


class SignalsTest(unittest.TestCase):
    def setUp(self):
        self.a = Attention()
        self.settings = dict(DEFAULTS)
        self.sample(0)

    def sample(self, t, **values):
        return self.a.observe(Signals(**values), self.settings, t)

    def test_one_check_until_return(self):
        self.assertIsNone(self.sample(128, idle=128))
        self.assertEqual(self.a.mode, "idle")
        self.assertEqual(self.sample(300, idle=300), "check")
        self.assertIsNone(self.sample(1800, idle=1800, music=True))
        self.assertEqual(self.a.mode, "away")
        self.sample(1810, idle=0)
        self.assertEqual(self.a.mode, "normal")
        self.assertGreater(self.a.hold_until, 1810)
        self.assertEqual(self.sample(2111, idle=301), "check")

    def test_game_beats_audience_and_music(self):
        self.assertEqual(self.sample(5, sharing=True, app="game", music=True), "game")
        self.assertIsNone(self.sample(7, app="game"))
        self.assertIsNone(self.sample(8, app="game", fullscreen=True))
        self.assertEqual(self.a.mode, "fullscreen")
        self.assertIsNone(self.sample(9, app="game"))

    def test_lock_no_ping(self):
        self.assertIsNone(self.sample(300, idle=300, locked=True))
        self.assertIsNone(self.sample(400, idle=400))
        self.settings["audience"] = "quiet"
        self.assertIsNone(self.sample(500, sharing=True))
        self.assertEqual(self.a.mode, "quiet")

    def test_app_dwell_cooldown(self):
        self.assertIsNone(self.sample(1, app="browser"))
        self.assertEqual(self.sample(4, app="browser"), "browser")
        self.sample(600)
        self.sample(610, app="browser")
        self.assertIsNone(self.sample(613, app="browser"))

    def test_music_and_spectators(self):
        self.assertEqual(self.sample(1, music=True), "sax")
        self.assertIsNone(self.sample(5, music=True))
        self.assertEqual(self.sample(8, sharing=True), "159")
        self.assertTrue(self.a.audience)
        self.assertIsNone(self.sample(15, sharing=True))
        self.sample(20)
        self.assertFalse(self.a.audience)

    def test_classify(self):
        for app, kind in (("Resolve.exe","resolve"), ("steam_app_570","dota2"), ("steam_app_123","game"),
                          ("chrome.exe","browser"), ("Steam","steam"), ("kitty","terminal")):
            self.assertEqual(classify(app), kind)

    def test_wayland_object_ids_follow_registry_order(self):
        names = (b"wl_seat", b"ext_idle_notifier_v1")
        for order in (names, names[::-1]):
            idle = IdleNotifications.__new__(IdleNotifications)
            idle.bound, idle.thresholds = {}, {5: 120, 6: 300}
            calls = []
            idle.send = lambda *args, calls=calls: calls.append(args)
            for n, interface in enumerate(order):
                idle.event(2, 0, struct.pack("=II", n, len(interface)+1) + interface + b"\0")
            self.assertEqual([idle.bound[key] for key in order], [3, 4])
            self.assertEqual(calls[-1], (idle.bound[names[1]], 1,
                                        struct.pack("=III", 6, 300000, idle.bound[names[0]])))

    def test_wayland_notifications(self):
        idle = IdleNotifications.__new__(IdleNotifications)
        idle.idle, idle.thresholds = 0, {5:120,6:300}
        idle.event(6, 0, b"")
        self.assertEqual(idle.idle, 300)
        idle.event(6, 1, b"")
        self.assertEqual(idle.idle, 0)

    def test_short_screenshot_is_not_broadcast(self):
        events = iter([b"screencast>>1,1\n", b"screencast>>0,1\n", b"screencast>>1,1\n", b"workspace>>2\n"])
        cast = CastEvents.__new__(CastEvents)
        cast.sock = SimpleNamespace(recv=lambda n: next(events))
        cast.partial = b""
        with patch("time.monotonic", side_effect=[1,1,2,2,6]):
            self.assertEqual([cast.read() for _ in range(4)], [False, False, False, True])
