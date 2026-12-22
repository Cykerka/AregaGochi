import unittest
from unittest.mock import Mock

from aregagochi.ui.tray import WATCHER, _watch_registration


class TrayRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.bus = Mock()
        self.bus.get_unique_name.return_value = ":1.42"
        self.glib = Mock(Error=RuntimeError)
        self.glib.Variant.side_effect = lambda signature, value: value
        self.timers = []
        self.glib.timeout_add_seconds.side_effect = lambda _, fn: self.timers.append(fn)
        gio = Mock()
        _watch_registration(gio, self.glib, "AyatanaAppIndicator3")
        self.appear, self.vanish = gio.bus_watch_name.call_args.args[-2:]
        self.appear(self.bus, WATCHER, ":1.50")

    def reply(self, items):
        self.timers.pop(0)()
        args = self.bus.call.call_args.args
        self.assertEqual(args[3], "Get")
        self.bus.call_finish.return_value.unpack.return_value = (items,)
        args[-1](self.bus, object())

    def test_slow_start_and_ignored_first_registration(self):
        self.bus.call_finish.side_effect = RuntimeError()
        self.reply([])
        self.bus.call_finish.side_effect = None
        for _ in range(2):
            self.reply([":1.420/StatusNotifierItem"])
            args = self.bus.call.call_args.args
            self.assertEqual(args[3], "RegisterStatusNotifierItem")
            self.assertEqual(args[4], ("/org/ayatana/NotificationItem/aregagochi_tray",))
        self.reply([":1.42/org/ayatana/NotificationItem/aregagochi_tray"])
        self.assertEqual(self.timers, [])
        self.assertEqual(self.bus.call.call_count, 6)

    def test_shell_restart_cancels_old_timer(self):
        self.vanish(self.bus, WATCHER)
        self.appear(self.bus, WATCHER, ":1.51")
        self.timers.pop(0)()
        self.bus.call.assert_not_called()
        self.reply([":1.42/StatusNotifierItem"])
        self.assertEqual(self.bus.call.call_count, 1)
        self.assertEqual(self.bus.call.call_args.args[0], ":1.51")
        self.assertEqual(self.timers, [])
