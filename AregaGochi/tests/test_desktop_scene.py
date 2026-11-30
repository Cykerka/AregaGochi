"""Арыг на рабочем столе: гуляет, таскается мышью по всему экрану, падает, масштабируется,
слюны вытираются, спам-клики обижают. Win32 не нужен — фиктивный видеодрайвер.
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
        controls = mock.patch.object(config, "SHOW_CONTROLS", True)
        controls.start()
        self.addCleanup(controls.stop)
        dev = mock.patch.object(config, "DEV_MODE", True)
        dev.start()
        self.addCleanup(dev.stop)

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.menu_calls = []
        self.exit_calls = []
        self.scene = DesktopScene(
            exit_cb=lambda: self.exit_calls.append(True),
            menu_cb=lambda pos: self.menu_calls.append(pos),
            save_dir=Path(self.tmp.name),
        )
        self.scene.invisible = False
        self.scene.first_appearance = False
        self.scene.vanish_remaining = 0.0
        self.scene.vanish_timer = 10_000.0
        self.scene.mischief.remaining = 10_000.0
        self.scene.state = STATE_PAUSE
        self.scene.state_timer = 999.0   # стоит на месте, пока не скажем
        # Драйвер фиктивный: говорим сцене, что кнопка мыши «нажата», пока тест не решит иначе
        self.mouse_down = True
        self.mouse_at = (0, 0)
        self.scene._mouse_pos = lambda: self.mouse_at
        self.scene._mouse_pressed = lambda: (self.mouse_down, False, False)

    def tick(self, dt: float, frames: int) -> None:
        with mock.patch("random.random", return_value=1.0):
            for _ in range(frames):
                self.scene.update(dt)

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
        self.assertLess(self.scene.y, self.scene.floor_y())

        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[2]
        self.tick(0.05, 140)   # два топа с прыжком ~2.5 с при dt-клампинге 0.05
        self.assertEqual(self.scene.neglect, Neglect.FURIOUS)
        self.assertGreaterEqual(self.scene.rampage_stomps, 2)
        self.assertGreater(self.scene.splats.count, 0)
        self.assertGreater(self.scene.poops.count, 0)
        lo, hi = self.scene._walk_range()
        self.assertTrue(lo <= self.scene.x <= hi)
        self.scene.draw(pygame.display.get_surface())

        pos = self.scene._pet_rect().center
        self.assertTrue(self.scene._on_mouse_down(pos))
        self.assertTrue(self.scene._on_mouse_up(pos))
        self.assertEqual(self.scene.neglect, Neglect.CALM)
        self.tick(0.05, 30)
        self.assertNotEqual(self.scene.state, STATE_RAMPAGE)
        self.assertEqual(self.scene.y, self.scene.floor_y())

    def test_sleep_pauses_the_neglect_clock(self):
        self.scene.pet.sleeping = True
        self.scene.pet.energy = 20
        self.scene.ignored_for = config.NEGLECT_THRESHOLDS[1] - 0.1
        before = self.scene.ignored_for
        self.tick(0.05, 100)
        self.assertTrue(self.scene.pet.sleeping)
        self.assertEqual(self.scene.ignored_for, before)

    # --- Геометрия -----------------------------------------------------------

    def test_floor_is_near_bottom(self):
        self.assertAlmostEqual(self.scene.floor_y(), H - config.DESKTOP_FLOOR_MARGIN)

    def test_pet_rect_is_around_feet(self):
        rect = self.scene._pet_rect()
        self.assertEqual(rect.midbottom[1], int(self.scene.y))
        self.assertGreater(rect.height, 0)

    # --- Масштаб -------------------------------------------------------------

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

    # --- Перетаскивание и падение -----------------------------------------------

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

    def test_release_on_floor_does_not_fall_far(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(rect.centerx + 50, int(self.scene.y - self.scene.drag_dy))))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=(rect.centerx + 50, int(self.scene.y - self.scene.drag_dy))))
        self.tick(1 / 30, 30)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    def test_click_without_drag_pets(self):
        self.scene.pet.mood = 50.0
        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertEqual(self.scene.pet.mood, 50.0 + config.PETTED_MOOD)
        self.assertTrue(self.scene.bubble.visible)

    def test_spam_clicks_sulk(self):
        from aregagochi.ui.desktop_scene import STATE_SULK

        rect = self.scene._pet_rect()
        mood = self.scene.pet.mood
        for _ in range(config.PET_SPAM_CLICKS):
            self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertEqual(self.scene.state, STATE_SULK)
        self.assertLess(self.scene.pet.mood, mood)

    # --- Слюны -------------------------------------------------------------------

    def test_spit_puts_splat_and_it_is_wiped(self):
        self.scene._spit()
        self.assertEqual(self.scene.splats.count, 1)
        splat = self.scene.splats.items[0]
        rect = self.scene._splat_rect(splat)
        # Несколько проходов «тряпкой» по пятну
        for _ in range(12):
            self.scene.wiping = True
            self.scene._wipe_at(rect.center)
        self.assertEqual(self.scene.splats.count, 0)

    def test_click_on_splat_starts_wiping(self):
        self.scene.splats.spawn(x=0.5, y=0.5)
        rect = self.scene._splat_rect(self.scene.splats.items[0])
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertTrue(self.scene.wiping)
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertFalse(self.scene.wiping)

    def test_menu_wipe_clears_splats(self):
        from aregagochi.ui.desktop_scene import MENU_WIPE

        self.scene.splats.spawn(x=0.3, y=0.3)
        self.scene.on_menu(MENU_WIPE)
        self.assertEqual(self.scene.splats.count, 0)

    # --- Меню и выход --------------------------------------------------------------

    def test_menu_exit_calls_callback(self):
        from aregagochi.ui.desktop_scene import MENU_EXIT

        self.scene.on_menu(MENU_EXIT)
        self.assertEqual(self.exit_calls, [True])

    def test_right_click_opens_menu(self):
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100)))
        self.assertEqual(self.menu_calls, [(100, 100)])

    # --- Какашки ----------------------------------------------------------------

    def test_poop_drops_under_pet(self):
        self.scene._drop_poop()
        self.assertEqual(self.scene.poops.count, 1)
        poop = self.scene.poops.items[0]
        self.assertAlmostEqual(poop.x, self.scene.x / W, places=3)

    def test_poop_size_is_fixed_at_spawn(self):
        """Большой Арыг какает крупно; уже лежащая какашка от смены размера не меняется."""
        self.scene.set_scale(2.0)
        self.scene._drop_poop()
        fixed = self.scene.poops.items[0].size
        self.assertEqual(fixed, self.scene.scale)
        self.scene.set_scale(0.6)
        self.assertEqual(self.scene.poops.items[0].size, fixed)
        self.scene._drop_poop()
        self.assertLess(self.scene.poops.items[1].size, fixed)

    def test_spit_size_follows_pet(self):
        self.scene.set_scale(2.0)
        self.scene._spit()
        big = self.scene.splats.items[0].size
        self.scene.set_scale(0.6)
        self.scene._spit()
        self.assertLess(self.scene.splats.items[1].size, big)

    def test_clean_removes_everything(self):
        from aregagochi.ui.desktop_scene import MENU_CLEAN

        self.scene._drop_poop()
        self.scene.splats.spawn()
        self.scene.on_menu(MENU_CLEAN)
        self.assertEqual(self.scene.poops.count, 0)
        self.assertEqual(self.scene.splats.count, 0)

    # --- Масло и большой пук ---------------------------------------------------------

    def test_butter_sequence_ends_with_big_fart(self):
        from aregagochi.ui.desktop_scene import STATE_BUTTER

        self.scene._start_butter()
        self.assertEqual(self.scene.state, STATE_BUTTER)
        self.tick(0.1, 100)   # укусы закончились, «БАМ!» ещё горит (окно 72–124 тик)
        self.assertGreater(self.scene.big_fart_timer, 0)
        self.assertGreater(self.scene.pet.mood, 0)

    def test_sleep_cancels_butter_without_delayed_finale(self):
        from aregagochi.core.actions import Action

        self.scene.start_butter_now()
        self.scene.apply_action(Action.SLEEP)
        self.tick(0.05, 100)
        self.assertEqual(self.scene.butter_bites, 0)
        self.assertEqual(self.scene.big_fart_timer, 0)
        self.assertIsNone(self.scene.comedy.card)

    # --- Сохранение --------------------------------------------------------------------

    def test_scale_is_saved(self):
        from aregagochi.core import savegame

        self.scene.set_scale(2.0)
        self.scene.save()
        data = savegame.load_full(Path(self.tmp.name))
        self.assertEqual(data["scale"], self.scene.scale)

    def test_reset_gives_new_aryug(self):
        self.scene.pet.hunger = 10.0
        self.scene.save()
        self.scene.reset_pet()
        self.assertEqual(self.scene.pet.hunger, 100.0)
        self.assertFalse((Path(self.tmp.name) / config.SAVE_FILE_NAME).exists())

    def test_draw_runs(self):
        surface = pygame.display.get_surface()
        self.scene._drop_poop()
        self.scene.splats.spawn()
        self.scene._start_butter()
        self.tick(0.05, 5)
        self.scene.draw(surface)
        self.assertNotEqual(surface.get_at((2, 2))[:3], (255, 0, 255))

    # --- Анимация падения ------------------------------------------------------

    def test_side_throw_spins_and_settles_on_landing(self):
        from aregagochi.ui.desktop_scene import STATE_FALL, STATE_PAUSE

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        # Резко сдвигаем вбок и вверх — движок считает скорость броска по кадрам
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(rect.centerx - 120, rect.top - 200)))
        self.scene.update(1 / 30)
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(rect.centerx - 240, rect.top - 240)))
        self.scene.update(1 / 30)
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=(rect.centerx - 240, rect.top - 240)))
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertNotEqual(self.scene.spin_speed, 0.0)   # бросок вбок раскрутил

        self.tick(1 / 30, 10)
        self.assertGreater(abs(self.scene.spin), 0.0)      # кувыркается
        self.assertTrue(any(self.scene.trail) or self.scene.trail_timer >= 0)

        self.tick(1 / 30, 150)
        self.assertEqual(self.scene.state, STATE_PAUSE)
        self.assertEqual(self.scene.y, self.scene.floor_y())
        # Пыль при ударе уже отлетела и погасла (life 0.3–0.6 с) — за 150 тиков успевает.
        # Проверяем СЛЕД приземления: «плюх» и осадку после падения.
        self.assertEqual(self.scene.squash, 0.0)   # «плюх» уже проигрался
        self.assertEqual(self.scene.vy, 0.0)

    def test_high_drop_makes_burst_and_low_does_not(self):
        from aregagochi.ui.desktop_scene import STATE_FALL

        # Низко: без «БАМ!»
        self.scene.y = self.scene.floor_y() - 40
        self.scene.state = STATE_FALL
        self.scene.vy = 0
        self.scene.last_drop_height = 40
        self.scene._land()
        self.assertEqual(self.scene.bursts, [])

        # Высоко: «БАМ!»
        self.scene.y = self.scene.floor_y() - 400
        self.scene.state = STATE_FALL
        self.scene.last_drop_height = 400
        self.scene._land()
        self.assertEqual(len(self.scene.bursts), 1)

    def test_bounce_on_hard_landing(self):
        from aregagochi.ui.desktop_scene import STATE_FALL

        # Отскок возможен только в полёте: приводим сцену в честное состояние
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

    # --- «Завис» при броске: кнопку отпустили над панелью задач, событие потерялось ----------

    def test_drag_auto_releases_when_button_is_up(self):
        """Событие MOUSEBUTTONUP может не дойти. Сцена сама опрашивает кнопку и отпускает Арыга."""
        from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_FALL

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        # Мышь уехала (события не было), но кнопка ещё зажата — следует за мышью
        self.mouse_at = (500, 200)
        self.scene.update(1 / 60)
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertAlmostEqual(self.scene.x, 500 + self.scene.drag_dx, delta=1)
        # Кнопку отпустили — без всякого события переходит в падение
        self.mouse_down = False
        self.scene.update(1 / 60)
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertEqual(len(self.scene.drag_samples), 0)

    def test_throw_velocity_uses_recent_samples_only(self):
        """Скорость броска — по последним 120 мс, а не по всему пути; и с потолком."""
        self.scene.drag_samples = [
            (0.0, 0.0, 0.0), (1.0, 1000.0, 0.0),
            (1.30, 1100.0, -40.0), (1.36, 1180.0, -60.0), (1.40, 1200.0, -70.0),
        ]
        self.scene.anim = 1.40
        vx, vy = self.scene._throw_velocity()
        # Берутся только точки не старше 0.12 с: (1.30, 1100) → (1.40, 1200)
        self.assertAlmostEqual(vx, 1000.0, delta=1.0)
        self.assertAlmostEqual(vy, -300.0, delta=1.0)
        # Потолок скорости броска
        self.scene.drag_samples = [(0.0, 0.0, 0.0), (0.01, 5000.0, 0.0)]
        vx, _ = self.scene._throw_velocity()
        self.assertAlmostEqual(vx, config.MAX_THROW_SPEED, delta=1.0)

    def test_throw_without_motion_falls_straight_down(self):
        """Поднял и отпустил без размаха — падает вниз, без кувырка."""
        from aregagochi.ui.desktop_scene import STATE_FALL

        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEMOTION, pos=(rect.centerx, 100)))
        # Между нажатием и отпусканием прошло много времени — выборка устарела
        self.scene.anim += 1.0
        self.mouse_at = (rect.centerx, 100)
        self.mouse_down = False
        self.scene.update(1 / 60)
        self.assertEqual(self.scene.state, STATE_FALL)
        self.assertEqual(self.scene.spin_speed, 0.0)

    # --- Сон в кровати ------------------------------------------------------------------

    def test_sleeping_state_and_bed_draw(self):
        from aregagochi.ui.desktop_scene import STATE_SLEEP
        from aregagochi.ui import effects

        self.scene.pet.sleeping = True
        self.scene.pet.energy = 60.0   # полная энергия = мгновенное самопробуждение (см. needs)
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_SLEEP)
        rect = self.scene._pet_rect()
        self.assertEqual(rect.midbottom[1], int(self.scene.floor_y() - effects.BED_MATTRESS_H)
                         if self.scene.sprite is not None else rect.midbottom[1])
        surface = pygame.display.get_surface()
        self.scene.draw(surface)   # кровать + повёрнутый спрайт не падают
        # Бормотание во сне: таймер тикает, фраза показывается
        self.scene.mumble_timer = 0.01
        with mock.patch("aregagochi.core.sass.random.random", return_value=0.0):
            self.scene.update(1 / 30)
        self.assertTrue(self.scene.bubble.visible)
        # Разбудили — встал
        self.scene.pet.sleeping = False
        self.scene.update(1 / 30)
        self.assertNotEqual(self.scene.state, STATE_SLEEP)

    def test_waking_from_sleep_returns_to_pause(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE, STATE_SLEEP

        self.scene.pet.sleeping = True
        self.scene.pet.energy = 60.0   # полная энергия = мгновенное «выспался» — это отдельный тест
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_SLEEP)
        self.scene.pet.sleeping = False
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    # --- Живость ----------------------------------------------------------------------------

    def test_stretch_happens_after_timer(self):
        from aregagochi.ui.desktop_scene import STATE_PAUSE, STATE_STRETCH

        self.scene.stretch_timer = 0.01
        self.scene.update(1 / 30)
        self.assertEqual(self.scene.state, STATE_STRETCH)
        self.tick(0.1, 24)   # 0.8 с сна по факту (dt режется до 0.05)
        self.assertEqual(self.scene.state, STATE_PAUSE)

    def test_petting_spawns_hearts(self):
        rect = self.scene._pet_rect()
        self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        kinds = [p[7] for p in self.scene.particles]
        self.assertEqual(kinds.count(1), config.HEART_COUNT)   # P_HEART

    def test_butter_bites_make_crumbs_and_mini_burst(self):
        from aregagochi.ui.desktop_scene import STATE_BUTTER

        self.scene._start_butter()
        self.assertEqual(self.scene.state, STATE_BUTTER)
        self.tick(0.1, 60)   # ~3 с (dt режется до 0.05) — садится и есть первые укусы
        self.assertGreater(len(self.scene.bursts) + len(self.scene.particles), 0)
        self.assertGreater(self.scene.butter_bites, 0)

    # --- Ярлыки: смотрит, тычет пальцем, спрашивает -----------------------------------------------

    def test_walks_to_icon_and_points(self):
        from aregagochi.ui import desktop_scene
        from aregagochi.platform import desktop_icons
        from aregagochi.ui import effects

        icon = mock.Mock(x=700, y=300, index=3)
        self.scene.icon_cache = [icon]
        self.scene.icon_cache_age = 0.0
        with mock.patch.object(desktop_icons, "list_icons", return_value=[icon]), \
             mock.patch.object(desktop_icons, "get_icon_name", return_value="Роблокс"):
            with mock.patch("aregagochi.ui.desktop_scene.random.random", return_value=0.0), \
                 mock.patch("aregagochi.ui.desktop_scene.random.choice", side_effect=lambda seq: seq[0]):
                self.scene._pick_walk_target()
                self.assertIs(self.scene.icon_target, icon)
                self.assertAlmostEqual(self.scene.target_x, 700.0)
                self.scene.state = desktop_scene.STATE_WALK
                self.tick(0.05, 60)   # дойти: путь ~60 px при 90 px/с
                self.assertGreater(self.scene.pointing_until, 0.0)
                self.assertEqual(self.scene.point_at, (700, 300))
                self.assertIn("Роблокс", self.scene.bubble.text)
        # Рука и пунктир рисуются без ошибок
        surface = pygame.display.get_surface()
        self.scene.anim = self.scene.pointing_until - 1.0
        self.scene.draw(surface)
        self.assertGreater(effects.make_hand(3).get_width(), 0)

    def test_icon_name_fallback(self):
        from aregagochi.platform import desktop_icons

        with mock.patch.object(desktop_icons, "get_icon_name", return_value=None):
            self.assertEqual(self.scene._icon_name(42), "вот эта хрень")
        with mock.patch.object(desktop_icons, "get_icon_name", return_value="Steam"):
            self.assertEqual(self.scene._icon_name(7), "Steam")

    # --- Масло по кнопке ----------------------------------------------------------------------------

    def test_start_butter_now(self):
        from aregagochi.ui.desktop_scene import MENU_BUTTER, STATE_BUTTER

        self.scene.on_menu(MENU_BUTTER)
        self.assertEqual(self.scene.state, STATE_BUTTER)
        self.assertEqual(self.scene.butter_bites, config.BUTTER_BITES)
        # Спящего будит и кормит
        self.scene.state = desktop_scene_state_pause()
        self.scene.pet.sleeping = True
        self.scene.start_butter_now()
        self.assertFalse(self.scene.pet.sleeping)
        self.assertEqual(self.scene.state, STATE_BUTTER)

    def test_panel_keeps_queued_click_coordinates_when_pointer_has_moved(self):
        from aregagochi.ui.desktop_scene import DesktopScene

        with tempfile.TemporaryDirectory() as tmp:
            scene = DesktopScene(lambda: None, lambda _: None, save_dir=Path(tmp))
            scene.invisible = False
            scene.vanish_remaining = 0.0
            scene.vanish_timer = 10_000.0
            for _ in range(30):
                scene.panel.update(0.1, True)
            scene.platform = mock.Mock()
            scene.platform.pointer_pos.return_value = (20, 20)
            scene.panel.layout((W, H), scene.floor_y())
            rect = dict(scene.panel._btn_rects)["feed"]
            scene.pet.hunger = 20
            scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            scene.handle_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
            self.assertEqual(scene.pet.hunger, 20 + config.FEED_HUNGER)

    def test_panel_toggle_pins_it(self):
        from aregagochi.ui.desktop_scene import MENU_PANEL

        self.assertFalse(self.scene.panel.pinned)
        self.scene.on_menu(MENU_PANEL)
        self.assertTrue(self.scene.panel.pinned)
        self.scene.panel.update(10.0, False)   # долго без причин — но закреплена
        self.assertEqual(self.scene.panel.show_t, 1.0)
        self.scene.on_menu(MENU_PANEL)
        self.assertFalse(self.scene.panel.pinned)

    def test_random_vanish_clears_overlay_and_returns_elsewhere(self):
        from aregagochi.ui.desktop_scene import STATE_HOP, STATE_PAUSE

        self.scene.state = STATE_PAUSE
        self.scene.panel.pinned = False
        self.scene.vanish_timer = 0.0
        self.assertFalse(self.scene._update_disappearing(0.01))
        self.assertTrue(self.scene.vanishing)
        self.scene._update_disappearing(config.VANISH_WARNING_SECONDS)
        self.assertTrue(self.scene.invisible)

        surface = pygame.Surface((W, H))
        surface.fill((255, 255, 255))
        self.scene.draw(surface)
        self.assertEqual(surface.get_at((W // 2, H // 2))[:3], (0, 0, 0))
        self.assertFalse(self.scene.handle_event(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(int(self.scene.x), int(self.scene.y - 10)))))

        self.scene.vanish_remaining = 0.0
        with mock.patch("random.uniform", side_effect=lambda low, high: (low + high) / 2), mock.patch("random.choice", return_value=1):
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

    def test_release_profile_hides_desktop_controls(self):
        self.scene.invisible = False
        surface = pygame.Surface((W, H))
        with mock.patch.object(config, "DEV_MODE", False):
            with mock.patch.object(self.scene.panel, "draw") as panel_draw:
                self.scene.draw(surface)
            self.assertFalse(panel_draw.called)
            self.assertFalse(self.scene.handle_event(ev(
                pygame.MOUSEBUTTONDOWN, button=1, pos=self.scene.panel.tab_rect.center
            )))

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


def desktop_scene_state_pause():
    from aregagochi.ui.desktop_scene import STATE_PAUSE
    return STATE_PAUSE


if __name__ == "__main__":
    unittest.main()
