import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from aregagochi import updates


class UpdateTests(unittest.TestCase):
    def test_select(self):
        release = {"tag_name": "v2.2.0", "assets": []}
        for win, name in [(True, "Aryg-Setup-2.2.exe"), (False, "Aryg-2.2-linux-x86_64.tar.gz")]:
            url = f"https://github.com/{updates.REPO}/releases/download/v2.2.0/{name}"
            asset = dict(name=name, browser_download_url=url, digest="sha256:"+"a"*64)
            release["assets"] = [asset]
            self.assertEqual(updates.select(release, win, "2.1.9"), ("2.2.0", url, "a"*64))
            self.assertIsNone(updates.select(release, not win, "2.1.9"))
            self.assertIsNone(updates.select(release, win, "2.2.0"))
            self.assertIsNone(updates.select(release, win, "2.10.0"))
            asset["digest"] = None
            self.assertIsNone(updates.select(release, win, "2.1.9"))

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(updates, "urlopen", return_value=io.BytesIO(b"bad")):
            with self.assertRaises(ValueError):
                updates.download("url", "a"*64, Path(temp)/"download")

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            root, work = Path(temp)/"live", Path(temp)/"work"
            (root/"data").mkdir(parents=True)
            (root/"data/custom").write_text("mine")
            (root/updates.MARK).write_text('{"data":{}}')
            stage = work/"AregaGochi"
            stage.mkdir(parents=True)
            with patch.object(updates.subprocess, "run"), patch.object(updates, "launch", side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    updates.linux_swap(root, work)
            self.assertTrue((root/updates.MARK).exists())
            self.assertEqual((root/"data/custom").read_text(), "mine")
            self.assertEqual((stage/"data/custom").read_text(), "mine")

    def test_offline_and_periodic(self):
        store = Mock()
        store.get.return_value = 0
        updater = updates.Updates(store)
        with patch.object(updates, "urlopen", side_effect=OSError), patch.object(updates.threading, "Thread") as thread:
            thread.side_effect = lambda target, **kw: Mock(start=target)
            updater.tick()
            updater.tick()
            self.assertFalse(updater.busy)
            self.assertIsNone(updater.offer)
            self.assertEqual(thread.call_count, 1)
            with patch.object(updates.time, "time", return_value=updater.due+1):
                updater.tick()
            self.assertEqual(thread.call_count, 2)
