import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from aregagochi import updates


class UpdateTests(unittest.TestCase):
    def test_rate_limit_uses_public_tag_and_exact_checksum(self):
        page = io.BytesIO()
        page.geturl = lambda: f"https://github.com/{updates.REPO}/releases/tag/v9.8.7"
        name = "Aryg-Setup-9.8.7.exe" if updates.WINDOWS else "Aryg-9.8.7-linux-x86_64.tar.gz"
        hashes = io.BytesIO(("a"*64 + "  " + name + "\n").encode())
        with patch.object(updates, "urlopen", side_effect=[OSError(), page, hashes]):
            self.assertEqual(updates.latest(), ("9.8.7",
                f"https://github.com/{updates.REPO}/releases/download/v9.8.7/{name}", "a"*64))

    def test_reject_unknown_redirect(self):
        page = io.BytesIO()
        page.geturl = lambda: "https://example.org/releases/tag/v9.8.7"
        with patch.object(updates, "urlopen", side_effect=[OSError(), page]):
            with self.assertRaises(ValueError):
                updates.latest()

    def test_missing_windows_root_retries_with_verified_context(self):
        reason = updates.ssl.SSLCertVerificationError()
        reason.verify_code = 20
        request = updates._request("https://api.github.com/")
        with patch.object(updates, "WINDOWS", True), patch.dict("sys.modules", {"certifi": Mock()}), \
                patch.object(updates.ssl, "create_default_context") as context, \
                patch.object(updates, "urlopen", side_effect=[updates.URLError(reason), "ok"]) as call:
            self.assertEqual(updates._open_https(request, timeout=8), "ok")
            call.assert_called_with(request, timeout=8, context=context.return_value)
        reason.verify_code = 62  # Hostname mismatch is never retried.
        with patch.object(updates, "WINDOWS", True), \
                patch.object(updates, "urlopen", side_effect=updates.URLError(reason)) as call:
            with self.assertRaises(updates.URLError):
                updates._open_https(request, timeout=8)
            call.assert_called_once()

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

    def test_hub_download_and_install_without_second_download(self):
        data = b"verified installer"
        digest = hashlib.sha256(data).hexdigest()
        offer = ("2.3.0", "https://github.com/example/setup.exe", digest)
        with tempfile.TemporaryDirectory() as folder, patch.object(updates, "WINDOWS", True), \
                patch.object(updates.config, "get_save_dir", return_value=Path(folder)), \
                patch.object(updates, "latest", return_value=offer), \
                patch.object(updates, "urlopen", return_value=io.BytesIO(data)) as network, \
                patch.object(updates.tempfile, "gettempdir", return_value=folder):
            desk = updates.HubUpdate()
            desk._run()
            self.assertEqual(desk.ready, offer)
            self.assertEqual(updates.cache_file(offer).read_bytes(), data)
            desktop = updates.Updates(Mock())
            desktop.install_cached(offer[0])
            self.assertEqual((desktop.work/"setup.exe").read_bytes(), data)
            network.assert_called_once()

    def test_hub_rejects_corrupt_download_and_offline(self):
        offer = ("2.3.0", "https://github.com/example/setup.exe", "a"*64)
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(updates.config, "get_save_dir", return_value=Path(folder)), \
                patch.object(updates, "latest", side_effect=[offer, OSError(), None]), \
                patch.object(updates, "urlopen", return_value=io.BytesIO(b"bad")):
            desk = updates.HubUpdate()
            desk._run()
            self.assertIsNone(desk.ready)
            self.assertFalse(updates.cache_file(offer).exists())
            self.assertIn("не прошла", desk.message)
            desk._run()
            self.assertIn("Не удалось", desk.message)
            desk._run()
            self.assertIn("последняя", desk.message)

    def test_hub_cache_is_checked_again_before_installation(self):
        offer = ("2.3.0", "https://github.com/example/setup.exe", "a"*64)
        with tempfile.TemporaryDirectory() as folder, patch.object(updates, "WINDOWS", True), \
                patch.object(updates.config, "get_save_dir", return_value=Path(folder)):
            path = updates.cache_file(offer)
            path.parent.mkdir()
            path.write_bytes(b"changed")
            desktop = updates.Updates(Mock())
            desktop.offer = offer
            with self.assertRaises(ValueError):
                desktop.install_cached(offer[0])
            self.assertIsNone(desktop.work)

    def test_content_merge(self):
        with tempfile.TemporaryDirectory() as folder:
            root, stage = Path(folder)/"old", Path(folder)/"new"
            for path in (root, stage):
                (path/"data").mkdir(parents=True)
            old = hashlib.sha256(b"old").hexdigest()
            manifest = {"data": {"data/edited": old, "data/default": old}}
            (root/updates.MARK).write_text(json.dumps(manifest))
            (root/"data/edited").write_bytes(b"user")
            (root/"data/default").write_bytes(b"old")
            (stage/"data/edited").write_bytes(b"new")
            (stage/"data/default").write_bytes(b"new")
            updates.preserve_edits(root, stage)
            self.assertEqual((stage/"data/edited").read_bytes(), b"user")
            self.assertEqual((stage/"data/default").read_bytes(), b"new")

    def test_windows_launch_uses_normalized_environment(self):
        with patch.object(updates, "WINDOWS", True), \
                patch.dict(updates.os.environ, {"SYSTEMROOT": "C:/Windows"}, clear=True), \
                patch.object(updates.subprocess, "CREATE_NO_WINDOW", 0, create=True), \
                patch.object(updates.subprocess, "Popen") as launch:
            updates.handoff(Path("staging"), "a"*64)
            self.assertEqual(Path(launch.call_args.args[0][0]),
                             Path("C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"))
            del updates.os.environ["SYSTEMROOT"]
            with self.assertRaises(OSError):
                updates.handoff(Path("staging"), "a"*64)
            launch.assert_called_once()

    def test_failed_handoff_keeps_hub_open(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Mock()
            updater = updates.Updates(store)
            updater.offer = ("2.3.0", "url", "digest")
            updater.work = Path(folder)/"download"
            updater.work.mkdir()
            with patch.object(updates, "handoff", side_effect=OSError):
                self.assertFalse(updater.tick())
            store.put.assert_not_called()
            self.assertIsNone(updater.work)
            self.assertTrue(updater.error)

    def test_invitation_waits_for_a_break(self):
        updater = updates.Updates(Mock())
        updater.offer = ("2.3.0", "url", "digest")
        scene = Mock(menu_open=False, throw_absence=0, invisible=True)
        scene.pet.sleeping = False
        conductor = Mock(blocked=False, scope=True)
        conductor.attention.mode = "normal"
        conductor.d = Mock(kind=None, settings={"enabled": True}, now=1, sleep_until=0)
        self.assertTrue(updater.can_show(conductor, scene))
        conductor.d.kind = "browser"
        self.assertFalse(updater.can_show(conductor, scene))
        conductor.d.kind = None
        conductor.attention.mode = "fullscreen"
        self.assertFalse(updater.can_show(conductor, scene))

    def test_download_bytes_and_deferred_handoff(self):
        data = b"a" * 300000
        response = io.BytesIO(data)
        response.length = len(data)
        updater = updates.Updates(Mock())
        updater.offer = ("2.3.0", "url", hashlib.sha256(data).hexdigest())
        with tempfile.TemporaryDirectory() as folder, patch.object(updates, "urlopen", return_value=response):
            updater.work = Path(folder)
            updates.download("https://example.com/build", updater.offer[2], updater.work / "build", updater._progress)
            self.assertEqual(updater.progress, (len(data), len(data)))
            with patch.object(updates, "handoff") as install:
                self.assertFalse(updater.tick(defer_install=True))
                self.assertTrue(updater.waiting)
                install.assert_not_called()
                self.assertTrue(updater.tick(defer_install=False))
                install.assert_called_once_with(Path(folder), updater.offer[2])
                self.assertIsNone(updater.work)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(updates, "urlopen", return_value=io.BytesIO(b"bad")):
            with self.assertRaises(ValueError):
                updates.download("https://example.com/build", "a"*64, Path(temp)/"download")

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
