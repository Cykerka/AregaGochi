import tempfile
import unittest
from pathlib import Path

from aregagochi import config
from aregagochi.core.mischief import Mischief
from aregagochi.core.session_control import StopRequest


class MischiefTests(unittest.TestCase):
    def test_all_scenes_play_before_any_repeats_and_each_expires(self):
        show = Mischief()
        seen = []
        for _ in show.KINDS:
            show.remaining = 0
            show.shock_cooldown = 0   # тяжёлые шутки иначе ждут своего окна
            seen.append(show.update(0.1))
            show.update(20)
            self.assertIsNone(show.kind)
            self.assertGreater(show.remaining, 0)
        self.assertEqual(set(seen), set(show.KINDS))

    def test_update_scene_is_part_of_the_rotation(self):
        self.assertIn("update", Mischief.KINDS)
        self.assertIn("update", Mischief.DURATION)

    def test_heavy_scenes_wait_for_the_shock_cooldown(self):
        show = Mischief()
        started = set()
        for _ in range(len(Mischief.KINDS)):
            show.remaining = 0
            show.shock_cooldown = 60.0   # окно ещё не открылось
            started.add(show.update(0.1))
            show.update(20)
        self.assertFalse(started & set(config.MISCHIEF_SHOCK_KINDS))
        self.assertTrue(started)   # обычные шутки при этом идут

    def test_heavy_scene_restarts_the_shock_cooldown(self):
        show = Mischief()
        show.shock_cooldown = 0
        for _ in range(len(Mischief.KINDS)):
            show.remaining = 0
            show.shock_cooldown = 0
            kind = show.update(0.1)
            show.update(20)
            if kind in config.MISCHIEF_SHOCK_KINDS:
                self.assertGreater(show.shock_cooldown, 0)
                return
        self.fail("ни одна тяжёлая шутка не выпала")

    def test_drag_or_sleep_cancels_scene_without_queueing_another(self):
        show = Mischief()
        show.remaining = 0
        show.update(0.1)
        show.update(0.1, available=False)
        self.assertIsNone(show.kind)
        # Resume with a fresh cooldown, rather than an immediate interruption.
        self.assertGreater(show.remaining, 0)


class StopRequestTests(unittest.TestCase):
    def test_sigterm_triggers_the_scene_exit_drama_and_restores_handler(self):
        import os
        import signal
        from unittest import mock
        from aregagochi.app import Game

        handlers = {}

        def fake_signal(signum, handler):
            previous = handlers.get(signum, signal.SIG_DFL)
            handlers[signum] = handler
            return previous

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}), \
                    mock.patch("aregagochi.config.get_save_dir", return_value=path), \
                    mock.patch("aregagochi.app.signal.signal", side_effect=fake_signal):
                game = Game(windowed=True)
                scene = mock.Mock()
                scene.exit_requested = False

                def request_exit():
                    scene.exit_requested = True

                scene._request_exit.side_effect = request_exit
                calls = 0

                def update(_dt):
                    nonlocal calls
                    calls += 1
                    if calls == 1:
                        handlers[signal.SIGTERM](signal.SIGTERM, None)

                scene.update.side_effect = update
                game.scene = scene
                game.clock = mock.Mock()
                game.clock.tick.return_value = 300
                game.run()

                scene._request_exit.assert_called_once_with()
                self.assertEqual(handlers[signal.SIGTERM], signal.SIG_DFL)

    def test_running_game_saves_and_exits_on_stop_request(self):
        import os
        from unittest import mock
        from aregagochi.app import Game

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}), mock.patch("aregagochi.config.get_save_dir", return_value=path):
                game = Game(windowed=True)
                scene = mock.Mock()
                scene.exit_requested = False
                scene.update.side_effect = lambda dt: StopRequest(path).send()
                game.scene = scene
                game.clock = mock.Mock()
                game.clock.tick.return_value = 300
                game.run()
                scene.update.assert_called_once()
                scene.save.assert_called_once()
                self.assertFalse(game.running)

    def test_stop_reaches_all_live_instances_but_not_a_later_launch(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            first, second = StopRequest(path), StopRequest(path)
            self.assertFalse(first.requested())
            StopRequest(path).send()
            self.assertTrue(first.requested())
            self.assertTrue(second.requested())
            later = StopRequest(path)
            self.assertFalse(later.requested())
            StopRequest(path).send()
            self.assertTrue(later.requested())

    def test_stop_cli_does_not_open_any_game_window(self):
        from unittest import mock
        from aregagochi import app

        with tempfile.TemporaryDirectory() as folder:
            with mock.patch("aregagochi.config.get_save_dir", return_value=Path(folder)), mock.patch.object(app, "Game") as game:
                request = StopRequest(Path(folder))
                app.main(["--stop"])
                game.assert_not_called()
                self.assertTrue(request.requested())


if __name__ == "__main__":
    unittest.main()
