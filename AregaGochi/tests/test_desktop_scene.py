"""Арыг на рабочем столе: гуляет, таскается мышью, падает, шалит, выходит.

Win32 не нужен — фиктивный видеодрайвер. Здесь проверяется поведение сцены,
а не прозрачность окна (она у каждой ОС своя, см. test_linux_overlay.py).
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
    HAVE_PYGAME = True
except ImportError:
    HAVE_PYGAME = False

from aregagochi import config

W, H = 1280, 720


def ev(kind, **attrs):
    return pygame.event.Event(kind, **attrs)


@unittest.skipUnless(HAVE_PYGAME, "нужен pygame: pip install -r requirements.txt")
class DesktopSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((W, H))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        from aregagochi.ui.desktop_scene import DesktopScene, STATE_PAUSE

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.exit_calls = []
        self.scene = DesktopScene(
            exit_cb=lambda: self.exit_calls.append(True),
            save_dir=Path(self.tmp.name),
        )
        self.scene.invisible = False
        self.scene.first_appearance = False
        self.scene.vanish_remaining = 0.0
        self.scene.vanish_timer = 10_000.0
        self.scene.mischief.remaining = 10_000.0
        self.scene.state = STATE_PAUSE
        self.scene.state_timer = 999.0
        # Драйвер фиктивный: говорим сцене, что кнопка мыши «нажата», пока тест не решит иначе
        self.mouse_down = True
        self.mouse_at = (0, 0)
        self.scene._mouse_pos = lambda: self.mouse_at
        self.scene._mouse_pressed = lambda: (self.mouse_down, False, False)

    def test_update_invitation(self):
        from aregagochi.updates import Updates
        store = mock.Mock()
        invitation = Updates(store)
        invitation.offer = ("2.3.0", "url", "hash")
        invitation.draw(pygame.display.get_surface(), self.scene)
        self.assertTrue(invitation.click(invitation.buttons[1].center))
        self.assertIsNone(invitation.offer)
        store.put.assert_called_once_with("update_later", invitation.due)

    def test_drag_final_position_without_motion(self):
        from aregagochi.ui.desktop_scene import STATE_FALL
        scene = self.scene
        scene._begin_drag(100, 100)
        x = scene.x
        scene._on_mouse_up((220, 100))
        self.assertEqual(scene.state, STATE_FALL)
        self.assertEqual(scene.x, x+120)

    def tick(self, dt: float, frames: int) -> None:
        with mock.patch("random.random", return_value=1.0):
            for _ in range(frames):
                self.scene.update(dt)

    # --- Геометрия и движение -------------------------------------------------

    def test_floor_is_near_bottom(self):
        self.assertAlmostEqual(self.scene.floor_y(), H - config.DESKTOP_FLOOR_MARGIN)

    def test_pet_rect_is_around_feet(self):
        rect = self.scene._pet_rect()
        self.assertEqual(rect.midbottom[1], int(self.scene.y))
        self.assertGreater(rect.height, 0)

    def test_pet_runs_and_jumps_on_its_own(self):
        from aregagochi.ui.desktop_scene import STATE_HOP, STATE_WALK

        self.scene.state = STATE_WALK
        self.scene.running = True
        self.scene.target_x = self.scene._walk_range()[1]
        before = self.scene.x
        self.tick(0.05, 4)
        self.assertAlmostEqual(self.scene.x - before, config.RUN_SPEED * 0.2)

        self.scene.next_hop_at = self.scene.anim
        self.tick(0.05, 7)
        self.assertEqual(self.scene.state, STATE_HOP)
        self.assertGreater(self.scene.floor_y() - self.scene.y, config.DESKTOP_HOP_HEIGHT * 0.8)
        self.tick(0.05, 9)
        self.assertEqual(self.scene.y, self.scene.floor_y())

    # --- Масштаб ---------------------------------------------------------------

    def test_scale_wheel_up_down(self):
        start = self.scene.scale
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=4, pos=(10, 10)))
        self.assertGreater(self.scene.scale, start)
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=5, pos=(10, 10)))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=5, pos=(10, 10)))
        self.assertLess(self.scene.scale, start)

    def test_scale_snaps_to_whole_pixels(self):
        """Пиксель-арт без мыла: высота всегда кратна нативной, спрайт без сглаживания."""
        nh = self.scene.native_height
        if not nh:
            self.skipTest("спрайт не найден")
        for _ in range(3):
            self.scene.step_scale(1)
            self.assertEqual(self.scene.current_height() % nh, 0)
            self.assertEqual(self.scene.sprite.get_height() % nh, 0)

    def test_scale_is_clamped(self):
        big = self.scene.set_scale(99)
        small = self.scene.set_scale(0.01)
        self.assertLessEqual(big, config.PET_SCALE_MAX + 0.01)
        self.assertGreaterEqual(small, config.PET_SCALE_MIN - 0.1)
        self.assertGreater(big, small)

    # --- Перетаскивание и падение ----------------------------------------------

    def test_high_rate_motion_keeps_only_recent_ordered_samples(self):
        scene = self.scene
        with mock.patch("time.monotonic", return_value=10.0) as clock:
            scene._begin_drag(0, 0)
            for index in range(8000):
                clock.return_value = 10 + index / 8000
                scene._drag_move((index // 4, 0))
            scene._drag_move((1999, 0), clock.return_value - 0.1)
            stamps = [point[0] for point in scene.drag_samples]
            self.assertEqual(stamps, sorted(stamps))
            self.assertLessEqual(stamps[-1] - stamps[0], config.THROW_KEEP_SECONDS + 1e-9)
            vx, vy = scene._throw_velocity()
            self.assertAlmostEqual(vx, 2000, delta=50)
            self.assertEqual(vy, 0)

    def test_drag_moves_pet_anywhere(self):
        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertEqual(self.scene.state, 2)  # STATE_DRAG
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(300, 200)))
        self.assertAlmostEqual(self.scene.x, 300 + self.scene.drag_dx, delta=1)
        self.assertAlmostEqual(self.scene.y, 200 + self.scene.drag_dy, delta=1)
        self.assertTrue(self.scene.drag_moved)

    def test_release_in_air_falls_and_lands(self):
        from aregagochi.ui.desktop_scene import STATE_FALL, STATE_PAUSE

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(400, 100)))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=(400, 100)))
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertLess(self.scene.y, self.scene.floor_y() - 100)
        self.assertTrue(self.scene.bubble.visible)   # ругнулся, что его бросили

        self.tick(1 / 30, 120)  # ~4 секунды — точно упадёт
        self.assertEqual(self.scene.state, STATE_PAUSE)
        self.assertEqual(self.scene.y, self.scene.floor_y())

    def test_click_without_drag_pets(self):
        self.scene.pet.mood = 50.0
        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertEqual(self.scene.pet.mood, 50.0)
        self.finish_tap()
        self.assertEqual(self.scene.pet.mood, 50.0 + config.PETTED_MOOD)
        self.assertTrue(self.scene.bubble.visible)

    def finish_tap(self):
        with mock.patch("time.monotonic", return_value=self.scene.pending_pet[0] + .01):
            self.scene.resolve_tap()

    def test_double_tap_only_slaps(self):
        s = self.scene
        s.pet.mood = 50
        for _ in range(2):
            s._on_mouse_down(s._pet_rect().center)
            s._on_mouse_up(s._pet_rect().center)
        self.assertEqual(s.pet.mood, 50 - config.SLAP_MOOD_PENALTY)
        self.assertFalse(s.particles)
        self.assertEqual(s.bursts[-1]["text"], "Подзатыльник!")

    def test_petting_spawns_hearts(self):
        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.finish_tap()
        self.assertEqual(self.scene.bursts[-1]["text"], "Погладил")
        kinds = [p[7] for p in self.scene.particles]
        self.assertEqual(kinds.count(1), config.HEART_COUNT)   # P_HEART

    def test_spam_clicks_sulk(self):
        from aregagochi.ui.desktop_scene import STATE_SULK

        rect = self.scene._pet_rect()
        mood = self.scene.pet.mood
        for _ in range(6):
            self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertEqual(self.scene.state, STATE_SULK)
        self.assertLess(self.scene.pet.mood, mood)

    def test_drag_auto_releases_when_button_is_up(self):
        """Событие MOUSEBUTTONUP может не дойти. Сцена сама опрашивает кнопку и отпускает Арыга."""
        from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_FALL

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.mouse_at = (500, 200)
        self.scene.update(1 / 60)
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertAlmostEqual(self.scene.x, 500 + self.scene.drag_dx, delta=1)
        self.mouse_down = False
        self.scene.update(1 / 60)
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertEqual(len(self.scene.drag_samples), 0)

    def test_throw_velocity_uses_recent_samples_only(self):
        """Скорость броска — по последним 120 мс, а не по всему пути; и с потолком."""
        import time

        now = time.monotonic()
        self.scene.drag_samples = [
            (now - 1.0, 0.0, 0.0), (now - 0.12, 1000.0, 0.0),
            (now - 0.10, 1100.0, -40.0), (now - 0.04, 1180.0, -60.0),
            (now, 1200.0, -70.0),
        ]
        vx, vy = self.scene._throw_velocity()
        # Старый медленный участок отброшен: скорость — по последним ~0.1 с.
        self.assertGreater(vx, config.STRONG_THROW_SPEED)
        self.assertLess(vy, -100.0)
        self.scene.drag_samples = [(now - 0.2, 0.0, 0.0), (now - 0.19, 5000.0, 0.0)]
        vx, _ = self.scene._throw_velocity()
        self.assertAlmostEqual(vx, config.MAX_THROW_SPEED, delta=1.0)

    def test_pause_at_edge_does_not_kill_a_fast_throw(self):
        """Рука замерла у края на пару кадров — бросок всё равно сильный."""
        import time

        now = time.monotonic()
        self.scene.drag_samples = [
            (now - 0.12, 400.0, 0.0),
            (now - 0.08, 900.0, 0.0),
            (now - 0.04, 1400.0, 0.0),
            (now, 1400.0, 0.0),          # отпустил после короткой паузы
        ]
        vx, _ = self.scene._throw_velocity()
        self.assertGreater(vx, config.STRONG_THROW_SPEED)

    @mock.patch("time.monotonic", return_value=100.0)
    def test_side_throw_spins_and_settles_on_landing(self, clock):
        from aregagochi.ui.desktop_scene import STATE_FALL, STATE_PAUSE

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        # Two distinct motion samples even with a coarse Windows clock.
        clock.return_value += .4
        self.mouse_at = (rect.centerx - 120, rect.top - 200)
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=self.mouse_at))
        self.scene.update(1 / 30)
        clock.return_value += .10
        self.mouse_at = (rect.centerx - 180, rect.top - 240)
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=self.mouse_at))
        self.scene.update(1 / 30)
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=self.mouse_at))
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertNotEqual(self.scene.spin_speed, 0.0)

        self.tick(1 / 30, 150)
        self.assertEqual(self.scene.state, STATE_PAUSE)
        self.assertEqual(self.scene.y, self.scene.floor_y())
        self.assertEqual(self.scene.squash, 0.0)
        self.assertEqual(self.scene.vy, 0.0)

    def test_high_drop_makes_burst_and_low_does_not(self):
        from aregagochi.ui.desktop_scene import STATE_FALL

        self.scene.y = self.scene.floor_y() - 40
        self.scene.state = STATE_FALL
        self.scene.vy = 0
        self.scene.last_drop_height = 40
        self.scene._land()
        self.assertEqual(self.scene.bursts, [])

        self.scene.y = self.scene.floor_y() - 400
        self.scene.state = STATE_FALL
        self.scene.last_drop_height = 400
        self.scene._land()
        self.assertEqual(len(self.scene.bursts), 1)

    def test_bounce_on_hard_landing(self):
        from aregagochi.ui.desktop_scene import STATE_FALL

        self.scene.state = STATE_FALL
        self.scene.y = self.scene.floor_y() - 1
        self.scene.vy = 1500
        self.scene._land()
        self.assertEqual(self.scene.state, STATE_FALL)       # отскочил — ещё падает
        self.assertLess(self.scene.vy, 0)
        self.assertEqual(self.scene.y, self.scene.floor_y())

    def test_spin_resets_when_dragged_again(self):
        rect = self.scene._pet_rect()
        self.scene.spin = 123.0
        self.scene.spin_speed = 50.0
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertEqual(self.scene.spin, 0.0)
        self.assertEqual(self.scene.spin_speed, 0.0)

    # --- Обида и игнор ----------------------------------------------------------

    def test_neglect_escalates_until_the_pet_gets_attention(self):
        from aregagochi.ui.desktop_scene import Neglect, STATE_RAMPAGE

        self.scene.next_hop_at = float("inf")
        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[0] - 0.01
        self.tick(0.05, 1)
        self.assertEqual(self.scene.neglect, Neglect.CALLING)
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(0, 0)))
        self.assertEqual(self.scene.neglect, Neglect.CALLING)

        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[1] - 0.01
        before = self.scene.x
        self.tick(0.05, 6)
        self.assertEqual(self.scene.neglect, Neglect.ANGRY)
        self.assertEqual(self.scene.state, STATE_RAMPAGE)
        self.assertGreater(abs(self.scene.x - before), config.RUN_SPEED * 0.3)

        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[2]
        self.tick(0.05, 60)
        self.assertEqual(self.scene.neglect, Neglect.FURIOUS)
        self.assertGreaterEqual(self.scene.rampage_stomps, 1)
        lo, hi = self.scene._walk_range()
        self.assertTrue(lo <= self.scene.x <= hi)
        self.scene.draw(pygame.display.get_surface())

        self.scene._mark_attention()
        self.assertEqual(self.scene.neglect, Neglect.CALM)
        self.tick(0.05, 5)
        self.assertNotEqual(self.scene.state, STATE_RAMPAGE)
        self.assertEqual(self.scene.y, self.scene.floor_y())

    def test_sleep_pauses_the_neglect_clock(self):
        self.scene.pet.sleeping = True
        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[1] - 0.1
        before = self.scene.ignored_for
        self.tick(0.05, 100)
        self.assertTrue(self.scene.pet.sleeping)
        self.assertEqual(self.scene.ignored_for, before)

    # --- Сон и живость ----------------------------------------------------------

    def test_sleeping_state_and_bed_draw(self):
        from aregagochi.ui.desktop_scene import STATE_SLEEP
        from aregagochi.ui import effects

        self.scene.pet.sleeping = True
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_SLEEP)
        rect = self.scene._pet_rect()
        if self.scene.sprite is not None:
            self.assertEqual(rect.midbottom[1], int(self.scene.floor_y() - effects.BED_MATTRESS_H))
        surface = pygame.display.get_surface()
        self.scene.draw(surface)
        self.scene.mumble_timer = 0.01
        with mock.patch("aregagochi.core.sass.random.random", return_value=0.0):
            self.scene.update(1 / 30)
        self.assertTrue(self.scene.bubble.visible)
        self.scene.pet.sleeping = False
        self.scene.update(1 / 30)
        self.assertNotEqual(self.scene.state, STATE_SLEEP)

    def test_waking_from_sleep_returns_to_pause(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE, STATE_SLEEP

        self.scene.pet.sleeping = True
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_SLEEP)
        self.scene.pet.sleeping = False
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    def test_stretch_happens_after_timer(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE, STATE_STRETCH

        self.scene.stretch_timer = 0.01
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_STRETCH)
        self.tick(0.1, 24)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    def test_footprints_fade_out(self):
        self.scene._spawn_footprint()
        self.assertEqual(len(self.scene.footprints), 1)
        self.scene._update_footprints(config.FOOTPRINT_LIFETIME + 0.1)
        self.assertEqual(self.scene.footprints, [])

    def test_cursor_chase_moves_toward_the_pointer(self):
        from aregagochi.ui.desktop_scene import STATE_CURSOR, STATE_PAUSE

        self.scene.x = 100
        self.mouse_at = (900, 400)
        self.scene._start_cursor_chase()
        self.assertEqual(self.scene.state, STATE_CURSOR)
        before = self.scene.x
        self.scene.update(0.05)
        self.assertGreater(self.scene.x, before)
        self.scene.cursor_chase_remaining = 0.0
        self.scene.update(0.05)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    # --- Исчезновения -----------------------------------------------------------

    def test_random_vanish_clears_overlay_and_returns_elsewhere(self):
        from aregagochi.ui.desktop_scene import STATE_HOP

        self.scene.state = 1  # STATE_PAUSE
        self.scene.vanish_timer = 0.0
        self.assertFalse(self.scene._update_disappearing(0.01))
        self.assertTrue(self.scene.vanishing)
        self.scene._update_disappearing(config.VANISH_WARNING_SECONDS + 0.01)
        self.assertTrue(self.scene.invisible)

        surface = pygame.Surface((W, H))
        surface.fill((255, 255, 255))
        self.scene.draw(surface)
        self.assertEqual(surface.get_at((W // 2, H // 2))[:3], (0, 0, 0))
        self.assertFalse(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=(int(self.scene.x), int(self.scene.y - 10))
        )))

        self.scene.vanish_remaining = 0.0
        with mock.patch("random.uniform", side_effect=lambda low, high: (low + high) / 2), \
             mock.patch("random.choice", side_effect=lambda items: items[-1]):
            self.scene._update_disappearing(0.05)
        self.assertFalse(self.scene.invisible)
        self.assertEqual(self.scene.state, STATE_HOP)

    def test_silent_start_uses_wall_time_and_appears_without_a_jump(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE

        self.scene.invisible = True
        self.scene.first_appearance = True
        self.scene.vanish_remaining = 1.0
        self.tick(0.5, 1)
        self.assertTrue(self.scene.invisible)
        self.assertAlmostEqual(self.scene.vanish_remaining, 0.5)
        self.tick(0.5, 1)
        self.assertFalse(self.scene.invisible)
        self.assertEqual(self.scene.state, STATE_PAUSE)
        self.assertEqual(self.scene.hop_height, 0.0)

    # --- Меню, автозапуск и выход ----------------------------------------------

    def test_right_click_opens_the_in_overlay_menu(self):
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100)))
        self.assertTrue(self.scene.menu_open)
        actions = [action for _rect, action, _label, _checked in self.scene.menu_rects]
        self.assertIn("exit", actions)
        self.assertIn("autostart", actions)

    def test_menu_click_outside_closes_it(self):
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100)))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(W - 2, H - 2)))
        self.assertFalse(self.scene.menu_open)

    def test_menu_scales_the_pet(self):
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100)))
        start = self.scene.scale
        bigger = next(row for row, action, _l, _c in self.scene.menu_rects if action == "bigger")
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=bigger.center))
        self.assertGreater(self.scene.scale, start)

    def test_menu_toggles_autostart_and_says_so(self):
        from aregagochi.ui.desktop_scene import MENU_AUTOSTART

        self.scene.platform = mock.Mock()
        self.scene.platform.is_autostart.return_value = False
        self.scene.platform.toggle_autostart.return_value = True
        self.scene._menu_action(MENU_AUTOSTART)
        self.scene.platform.toggle_autostart.assert_called_once_with()
        self.assertTrue(self.scene.bubble.visible)

    def test_menu_exit_panics_then_really_exits(self):
        from aregagochi.ui.desktop_scene import MENU_EXIT, STATE_PANIC

        self.scene._menu_action(MENU_EXIT)
        self.assertEqual(self.scene.state, STATE_PANIC)
        self.assertFalse(self.scene.exit_requested)
        self.assertGreater(self.scene.panic_timer, 0.0)

        self.tick(0.05, 40)
        self.assertTrue(self.scene.exit_requested)
        self.assertEqual(self.exit_calls, [True])

    def test_second_exit_selection_exits_immediately(self):
        from aregagochi.ui.desktop_scene import MENU_EXIT

        self.scene._menu_action(MENU_EXIT)
        self.scene._menu_action(MENU_EXIT)
        self.assertTrue(self.scene.exit_requested)
        self.assertEqual(self.exit_calls, [True])

    # --- Шалости ----------------------------------------------------------------

    def test_all_mischief_scenes_render_and_note_can_be_dismissed(self):
        surface = pygame.Surface((W, H))
        for kind in self.scene.mischief.KINDS:
            self.scene.mischief.kind = kind
            self.scene.mischief.elapsed = 2.0
            self.scene.mischief_stage.text = "Требую внимания и ещё одну бумажку!"
            self.scene.draw(surface)
        self.scene.mischief.kind = "note"
        self.scene.draw(surface)
        close = self.scene.mischief_stage.close_rect
        self.assertGreater(close.width, 0)
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=close.center
        )))
        self.assertIsNone(self.scene.mischief.kind)

    def test_fake_update_toast_can_be_dismissed(self):
        surface = pygame.Surface((W, H))
        self.scene.mischief.kind = "update"
        self.scene.mischief.elapsed = 1.0
        self.scene.draw(surface)
        dismiss = self.scene.mischief_stage.dismiss_rect
        self.assertGreater(dismiss.width, 0)
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=dismiss.center
        )))
        self.assertIsNone(self.scene.mischief.kind)
        self.assertTrue(self.scene.bubble.visible)

    def test_fake_blue_screen_closes_on_any_click(self):
        surface = pygame.Surface((W, H))
        self.scene.mischief.kind = "bsod"
        self.scene.mischief.elapsed = 1.0
        self.scene.draw(surface)
        self.assertEqual(
            self.scene.mischief_stage.dismiss_rect.size, surface.get_rect().size
        )
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=(4, 4)
        )))
        self.assertIsNone(self.scene.mischief.kind)

    def test_glitch_swallows_clicks_until_ok(self):
        surface = pygame.Surface((W, H))
        self.scene.mischief.kind = "glitch"
        self.scene.mischief.elapsed = 1.0
        self.scene.draw(surface)
        ok = self.scene.mischief_stage.dismiss_rect
        self.assertLess(ok.width, W)
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=(3, 3)
        )))
        self.assertEqual(self.scene.mischief.kind, "glitch")
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=ok.center
        )))
        self.assertIsNone(self.scene.mischief.kind)

    def test_fake_files_are_painted_and_dismissed_by_click(self):
        surface = pygame.Surface((W, H))
        self.scene.mischief.kind = "files"
        self.scene.mischief.elapsed = 0
        self.scene.draw(surface)
        resting = self.scene.mischief_stage.file_rects[0].top
        self.scene.mischief.elapsed = 3.0
        self.scene.draw(surface)
        files = self.scene.mischief_stage.file_rects
        self.assertEqual(len(files), 4)
        self.assertLess(files[0].top, resting)
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=files[0].center
        )))
        self.assertIsNone(self.scene.mischief.kind)

    def test_drawn_task_manager_is_dismissed_and_mentions_aryg(self):
        surface = pygame.Surface((W, H))
        self.scene.mischief.kind = "taskmgr"
        self.scene.mischief.elapsed = 1.0
        self.scene.draw(surface)
        window = self.scene.mischief_stage.dismiss_rect
        self.assertGreater(window.width, 0)
        rows = self.scene.mischief_stage.TASKMGR_ROWS
        self.assertIn("Aryg", rows[0][0])          # шутка видна в названии
        self.assertIn("Windows", rows[0][0])
        self.assertTrue(self.scene.handle_event(ev(
            pygame.MOUSEBUTTONDOWN, button=1, pos=window.center
        )))
        self.assertIsNone(self.scene.mischief.kind)

    # --- Сильный бросок ---------------------------------------------------------

    def _hard_throw(self, direction=1):
        """Отпустить Арыга с большой горизонтальной скоростью из центра."""
        from aregagochi.ui.desktop_scene import STATE_DRAG

        self.scene.x = W / 2
        self.scene.y = self.scene.floor_y()
        self.scene.state = STATE_DRAG
        self.scene.anim = 0.10
        self.scene.drag_samples = [
            (0.00, self.scene.x, self.scene.y),
            (0.05, self.scene.x + direction * 120, self.scene.y - 30),
            (0.10, self.scene.x + direction * 240, self.scene.y - 60),
        ]
        with mock.patch("random.uniform", side_effect=lambda low, high: (low + high) / 2):
            self.scene._release()

    def test_hard_throw_from_center_leaves_the_screen_without_clamping(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE

        self._hard_throw(+1)
        self.assertTrue(self.scene.tossed_offscreen)
        self.assertGreater(abs(self.scene.spin_speed), 0)
        farthest = self.scene.x
        for _ in range(400):
            self.scene.update(1 / 60)
            farthest = max(farthest, self.scene.x)
            if self.scene.invisible:
                break
        # Раньше координата зажималась до w - half: до края было не долететь.
        self.assertGreater(farthest, W)
        self.assertTrue(self.scene.invisible)
        self.assertGreater(self.scene.throw_absence, 0)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    def test_throw_absence_uses_real_time_then_returns(self):
        from aregagochi.ui.desktop_scene import STATE_HOP

        self._hard_throw(-1)
        for _ in range(400):
            self.scene.update(1 / 60)
            if self.scene.invisible:
                break
        self.assertTrue(self.scene.invisible)
        self.assertGreater(self.scene.throw_absence, 1.0)

        # Пока окно скрыто, оно рисуется редко: dt приходит большой.
        self.scene.update(0.5)
        self.assertLess(self.scene.throw_absence, 14.0)
        self.assertTrue(self.scene.invisible)

        self.scene.throw_absence = 0.1
        self.scene.update(0.5)
        self.assertFalse(self.scene.invisible)
        self.assertTrue(self.scene.returned_from_throw)
        self.assertEqual(self.scene.state, STATE_HOP)

    def test_weak_throw_does_not_leave_the_screen(self):
        from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_FALL

        self.scene.x = 100
        self.scene.y = self.scene.floor_y()
        self.scene.state = STATE_DRAG
        self.scene.anim = 0.10
        self.scene.drag_samples = [
            (0.00, self.scene.x, self.scene.y),
            (0.10, self.scene.x + 30, self.scene.y - 10),
        ]
        self.scene._release()
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertFalse(self.scene.tossed_offscreen)

    def test_slap_makes_him_sulk_then_storm_off_and_stay_away(self):
        from aregagochi.ui.desktop_scene import STATE_SULK

        self.scene._mouse_pos = lambda: (-100, -100)
        self.scene._mouse_pressed = lambda: (False, False, False)
        self.scene.x = W / 2
        self.scene.y = self.scene.floor_y()
        self.scene.state = STATE_SULK
        self.scene.invisible = False
        self.scene.vanishing = False
        self.scene._on_slap()
        self.assertTrue(self.scene.leaving_after_slap)
        self.assertEqual(self.scene.state, STATE_SULK)

        for _ in range(int(config.SLAP_SULK_SECONDS * 60) + 10):
            self.scene.update(1 / 60)
        from aregagochi.ui.desktop_scene import STATE_WALK

        self.assertTrue(self.scene.storming)
        self.assertEqual(self.scene.state, STATE_WALK)

        for _ in range(600):
            self.scene.update(1 / 60)
            if self.scene.invisible:
                break
        self.assertTrue(self.scene.invisible)
        self.assertFalse(self.scene.storming)
        self.assertGreaterEqual(self.scene.throw_absence, config.SLAP_LEAVE_SECONDS[0])

    # --- Настроение -------------------------------------------------------------

    def test_anger_face_is_temporary(self):
        from aregagochi.core.pet import Mood

        self.scene.pet.mood = 2.0
        self.scene._on_slap()
        self.assertEqual(self.scene._expression_mood(), Mood.ANGRY)
        self.scene.anim += config.MAX_SULK_SECONDS + 1
        self.assertEqual(self.scene._expression_mood(), Mood.SAD)
        self.scene.pet.mood = 70.0
        self.assertEqual(self.scene._expression_mood(), Mood.NEUTRAL)

    def test_mood_recovers_from_a_saved_low_state(self):
        self.scene.pet.ignoring = False
        self.scene.pet.sleeping = False
        self.scene.pet.mood = 20.0
        self.scene.pet.update(60.0)
        self.assertGreater(self.scene.pet.mood, 20.0)
        self.assertLessEqual(self.scene.pet.mood, config.START_MOOD)

    # --- Сохранение -------------------------------------------------------------

    def test_scale_is_saved(self):
        from aregagochi.core import savegame

        self.scene.set_scale(2.0)
        self.scene.save()
        data = savegame.load_full(Path(self.tmp.name))
        self.assertEqual(data["scale"], self.scene.scale)

    def test_reset_gives_new_aryug(self):
        self.scene.pet.mood = 10.0
        self.scene.save()
        self.scene.reset_pet()
        self.assertEqual(self.scene.pet.mood, config.START_MOOD)
        self.assertFalse((Path(self.tmp.name) / config.SAVE_FILE_NAME).exists())

    def test_draw_runs_and_paints_transparent_black(self):
        surface = pygame.Surface((W, H))
        surface.fill((255, 0, 255))
        self.scene.draw(surface)
        self.assertEqual(surface.get_at((2, 2))[:3], (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
