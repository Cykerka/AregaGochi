"""Платформенный слой: автозапуск и музыка без реального рабочего стола."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aregagochi import platform
from aregagochi.platform import autostart, music


class FacadeTests(unittest.TestCase):
    def test_facade_exposes_shared_controls(self):
        for name in ("is_autostart", "set_autostart", "toggle_autostart",
                     "is_music_playing", "make_dpi_aware", "get_work_area",
                     "apply_desktop_window", "set_always_on_top"):
            self.assertTrue(hasattr(platform, name), name)

    def test_desktop_mode_is_supported_on_this_platform(self):
        if sys.platform.startswith(("win", "linux")):
            self.assertTrue(platform.DESKTOP_MODE_SUPPORTED)

    def test_pythonw_launch_on_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            interpreter = Path(tmp) / "python.exe"
            windowed = interpreter.with_name("pythonw.exe")
            with mock.patch.object(autostart, "_is_windows", return_value=True), \
                 mock.patch.object(sys, "executable", str(interpreter)):
                self.assertEqual(autostart.launcher_argv()[0], str(interpreter))
                windowed.touch()
                self.assertEqual(autostart.launcher_argv(), [str(windowed), "-m", "aregagochi"])

    def test_launcher_uses_python_module_in_source_mode(self):
        self.assertFalse(getattr(sys, "frozen", False))
        self.assertEqual(autostart.launcher_argv()[-2:], ["-m", "aregagochi"])


@unittest.skipUnless(sys.platform.startswith("linux"), "XDG autostart — только Linux")
class LinuxAutostartTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = mock.patch.dict(
            os.environ, {"XDG_CONFIG_HOME": self.tmp.name}, clear=False
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.path = Path(self.tmp.name) / "autostart" / autostart.LINUX_NAME

    def test_toggle_writes_and_removes_a_visible_desktop_file(self):
        self.assertFalse(autostart.is_autostart())
        self.assertTrue(autostart.toggle_autostart())
        self.assertTrue(autostart.is_autostart())
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("[Desktop Entry]", text)
        self.assertIn("Exec=", text)
        self.assertIn("Path=", text)
        self.assertIn("X-GNOME-Autostart-enabled=true", text)
        self.assertFalse(autostart.toggle_autostart())
        self.assertFalse(self.path.exists())

    def test_recognizes_legacy_startup_without_duplicate_or_unrelated_deletion(self):
        previous = self.path.with_name("aryg.desktop")
        previous.parent.mkdir()
        previous.write_text("[Desktop Entry]\nName=AregaGochi\n")
        self.assertTrue(autostart.is_autostart())
        self.assertTrue(autostart.set_autostart(True))
        self.assertFalse(self.path.exists())
        self.assertTrue(autostart.set_autostart(False))
        self.assertFalse(previous.exists())
        previous.write_text("[Desktop Entry]\nName=Other\n")
        self.assertFalse(autostart.is_autostart())
        self.assertTrue(autostart.set_autostart(False))
        self.assertTrue(previous.exists())

    def test_desktop_exec_quotes_paths_and_literal_field_codes(self):
        root = "/tmp/дом с пробелом 100%"
        with mock.patch.object(autostart, "launcher_argv", return_value=[root + "/python", "-m", "aregagochi"]), \
                mock.patch.object(autostart, "working_dir", return_value=root):
            self.assertTrue(autostart.set_autostart(True))
        lines = self.path.read_text().splitlines()
        self.assertIn('Exec="/tmp/дом с пробелом 100%%/python" "-m" "aregagochi"', lines)
        self.assertIn("Path=" + root, lines)

    def test_reject_multiline_desktop_entry(self):
        with mock.patch.object(autostart, "working_dir", return_value="/tmp/path\nName=Unexpected"):
            self.assertFalse(autostart.set_autostart(True))
        self.assertFalse(self.path.exists())

    def test_disable_is_idempotent(self):
        self.assertTrue(autostart.set_autostart(False))
        self.assertFalse(autostart.is_autostart())


@unittest.skipUnless(sys.platform.startswith("linux"), "playerctl — только Linux")
class LinuxMusicTests(unittest.TestCase):
    def test_no_playerctl_means_no_dancing(self):
        with mock.patch("aregagochi.platform.music.shutil.which", return_value=None):
            self.assertFalse(music.is_music_playing())

    def test_playing_status_is_detected(self):
        result = mock.Mock(stdout="Playing\n", returncode=0)
        with mock.patch("aregagochi.platform.music.shutil.which", return_value="/usr/bin/playerctl"), \
             mock.patch("aregagochi.platform.music.subprocess.run", return_value=result):
            self.assertTrue(music.is_music_playing())

    def test_playerctl_error_means_no_dancing(self):
        with mock.patch("aregagochi.platform.music.shutil.which", return_value="/usr/bin/playerctl"), \
             mock.patch("aregagochi.platform.music.subprocess.run", side_effect=OSError):
            self.assertFalse(music.is_music_playing())


if __name__ == "__main__":
    unittest.main()
