import unittest
from unittest.mock import patch
from aregagochi.platform.focus import browser_profile
from aregagochi.platform import linux_x11, linux_wayland


class ReleaseTests(unittest.TestCase):
    def test_site_labels(self):
        for title, expected in [('Кот — YouTube - Mozilla Firefox', 'youtube'),
                                ('(4) Roblox - Google Chrome', 'obby'),
                                ('YouTube Music', 'music'), ('Автор - Twitch', 'twitch'),
                                ('Как открыть YouTube без браузера', 'browser'),
                                ('NotYouTube', 'browser'), ('Поиск • HDrezka', 'cinema')]:
            self.assertEqual(browser_profile(title), expected)

    def test_transparent_clicks(self):
        with patch.multiple(linux_x11, _paint_bounds=(50, 100, 10, 2), _mask_bits=bytes([1,0,0,2])):
            self.assertFalse(linux_x11._in_shape((49, 101)))
            self.assertFalse(linux_x11._in_shape((51, 100)))
            self.assertTrue(linux_x11._in_shape((59, 101)))

    def test_scroll(self):
        with patch.object(linux_wayland, '_drag_capture', False), patch.object(linux_wayland, '_post') as post:
            for dy in (-1, 1):
                linux_wayland._on_scroll(None, 0, dy)
            self.assertEqual([call.args[-1] for call in post.call_args_list], [4,5])
