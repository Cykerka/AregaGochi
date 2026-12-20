"""Арыг живёт прямо на рабочем столе: прозрачное окно поверх всех окон.

Что здесь живёт:
  * перетаскивание по всему экрану и честный бросок (скорость по последним
    120 мс движения мыши, отпускание проверяется опросом реальной кнопки);
  * падение: гравитация, кувырок, растяжение, след, отскоки, пыль и «БАМ!»;
  * походка с пылью и затухающими следами, дыхание, оглядывание, потягивание;
  * поглаживание, подзатыльник двойным кликом, обида и игнор;
  * сон в пиксельной кровати, танец под музыку, погоня за курсором;
  * короткие комедийные сцены (записка, двойник, истерика, подглядывание,
    фейковое обновление, фейковые файлы, глитч и синий экран) — всё рисуется
    внутри оверлея;
  * собственное меню поверх рабочего стола: масштаб, сон, автозапуск, выход.

Никаких настоящих системных окон, уведомлений и вмешательства в чужие
процессы: «вирусность» только в шутках и поведении.
"""

from __future__ import annotations

import math
import random
import time
from collections import deque
from enum import IntEnum

import pygame

from aregagochi import config
from aregagochi.core.behavior import BehaviorEngine, MODES
from aregagochi.core.mischief import Mischief
from aregagochi.core.pet import Mood
from aregagochi.ui import effects
from aregagochi.ui.mischief import MischiefStage
from aregagochi.ui.pet_scene import PetScene
from aregagochi.ui.text import load_font

# --- Пункты собственного меню (правый клик) ---------------------------------

MENU_BIGGER = "bigger"
MENU_SMALLER = "smaller"
MENU_SLEEP = "sleep"
MENU_AUTOSTART = "autostart"
MENU_RESET = "reset"
MENU_EXIT = "exit"

# --- Состояния ---------------------------------------------------------------

(STATE_WALK, STATE_PAUSE, STATE_DRAG, STATE_FALL, STATE_DANCE, STATE_SULK,
 STATE_SLEEP, STATE_STRETCH, STATE_HOP, STATE_RAMPAGE, STATE_CURSOR,
 STATE_PANIC) = range(12)

DRAG_THRESHOLD = 6.0   # px — меньше этого считается «кликнул, а не тащил»

DUST_COLORS = ((210, 210, 210), (170, 170, 170), (130, 130, 130))
BURST_WORDS = ("БАМ!", "БУМ!", "ШЛЁП!", "ХРЯСЬ!", "БАЦ!")

# Шутки, которые закрываются кликом: сцена → что сказать при закрытии.
DISMISS_PHRASES = {
    "note": "note_dismissed",
    "update": "update_dismissed",
    "files": "file_reaction",
    "glitch": "glitch_dismissed",
    "bsod": "bsod_dismissed",
    "taskmgr": "taskmgr_dismissed",
}

# Виды частиц
P_DUST, P_HEART = 0, 1


class Neglect(IntEnum):
    CALM = 0
    CALLING = 1
    ANGRY = 2
    FURIOUS = 3


class DesktopScene(PetScene):
    """Питомец на рабочем столе: гуляет, таскается, летает, спит и шалит."""

    sprite_height = config.DESKTOP_PET_HEIGHT

    def __init__(self, exit_cb=None, save_dir=None, platform_api=None) -> None:
        super().__init__(save_dir)
        self.exit_cb = exit_cb
        self.platform = platform_api
        self.exit_requested = False

        self.font_menu = load_font(config.MENU_FONT_SIZE)
        self.font_burst = load_font(22)
        self.font_small_burst = load_font(16)
        self._heart = effects.make_heart(3)

        # --- Позиция и движение ---
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.state = STATE_WALK
        self.state_timer = 0.0
        self.target_x = 0.0
        self.running = False

        # --- Обида и игнор ---
        self.ignored_for = 0.0
        self.neglect_announced = Neglect.CALM
        self.ignore_started = 0.0

        # --- Прыжки и разнос ---
        self.next_hop_at = random.uniform(*config.DESKTOP_HOP_INTERVAL)
        self.hop_elapsed = 0.0
        self.hop_height = 0.0
        self.rampage_stomps = 0
        self.next_rage_quip_at = 0.0

        # --- Исчезновения ---
        self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
        self.vanish_remaining = random.uniform(*config.FIRST_APPEAR_DELAY)
        self.vanishing = False
        self.invisible = True
        self.first_appearance = True
        self.music_check_timer = config.MUSIC_CHECK_COOLDOWN

        # --- Перетаскивание и бросок ---
        self.drag_dx = 0.0
        self.drag_dy = 0.0
        self.drag_started = False
        self.drag_moved = False
        self.drag_origin = (0.0, 0.0)
        self.drag_samples: deque[tuple[float, float, float]] = deque()
        self._mouse_pos = pygame.mouse.get_pos
        self._mouse_pressed = pygame.mouse.get_pressed
        self.pending_pet = None
        self.stage_pose = None
        self.mouse_x = self.mouse_y = 0

        # --- Падение ---
        self.squash = 0.0
        self.last_drop_height = 0.0
        self.bounces = 0
        self.spin = 0.0
        self.spin_speed = 0.0
        self.stretch = 0.0
        self.settle = 0.0
        self.trail: list[tuple[float, float, float]] = []
        self.trail_timer = 0.0
        self.particles: list[list] = []
        self.bursts: list[dict] = []
        # Сильный бросок: улетает за край и пропадает на время.
        self.tossed_offscreen = False
        self.throw_streak = self.pet_streak = 0
        self.touch_bounds = None
        self.last_pet_at = None
        self.throw_absence = 0.0
        self.returned_from_throw = False
        # Ручная переноска: после отпускания Арыг остаётся там, куда его
        # положили, а не телепортируется в точку выхода сцены.
        self.manual_placed = False
        # Обиделся и уходит: сначала стоит надувшись, потом топает за край.
        self.storming = False
        self.leaving_after_slap = False

        # --- Живость ---
        self.look_timer = random.uniform(*config.LOOK_AROUND_RANGE)
        self.stretch_timer = random.uniform(*config.STRETCH_INTERVAL)
        self.step_dust_timer = 0.0
        self.footprint_timer = 0.0
        self.mumble_timer = random.uniform(*config.SLEEP_TALK_RANGE)
        self.footprints: list[list] = []

        # --- Погоня за курсором ---
        self.cursor_timer = random.uniform(*config.CURSOR_CHASE_INTERVAL)
        self.cursor_chase_remaining = 0.0

        # --- Сцены и меню ---
        self.bubble.hide()  # Первое приветствие звучит при появлении.
        self.behavior = BehaviorEngine(self.intensity)
        self.mischief = Mischief()
        self.mischief_stage = MischiefStage()
        self.stage_rect = None
        self.other_half = None
        self.menu_open = False
        self.menu_rect = pygame.Rect(0, 0, 0, 0)
        self.menu_rects: list[tuple[pygame.Rect, str, str, bool]] = []

        # --- Паника при выходе ---
        self.panic_timer = 0.0

        self._place_initial()

    # --- Где Арыг ------------------------------------------------------------

    def _place_initial(self) -> None:
        w, _h = self._screen_size()
        self.x = w * 0.5
        self.y = self.floor_y()
        self._pick_walk_target()

    def _screen_size(self) -> tuple[int, int]:
        surface = pygame.display.get_surface()
        if surface is None:
            return config.WINDOW_SIZE
        return surface.get_size()

    def floor_y(self) -> float:
        """Y ног Арыга, когда он стоит на полу (верх панели задач)."""
        _, h = self._screen_size()
        return float(h - config.DESKTOP_FLOOR_MARGIN)

    def lying(self) -> bool:
        return self.pet.sleeping and self.sprite is not None and self.state != STATE_DRAG

    def _pet_rect(self) -> pygame.Rect:
        if self.sprite is None:
            h = max(24, self.current_height())
            rect = pygame.Rect(0, 0, max(40, int(h * 0.6)), h)
        else:
            rect = self.sprite.get_rect()
        if self.lying():
            rect.size = (rect.height, rect.width)
            rect.midbottom = (int(self.x), int(self.floor_y() - effects.BED_MATTRESS_H))
        else:
            rect.midbottom = (int(self.x), int(self.y))
        return rect

    def _head_top(self) -> int:
        return self._pet_rect().top

    def _bubble_anchor(self) -> tuple[int, int]:
        rect = self._pet_rect()
        if self.lying():
            head_x = int(self.x + self.facing * (rect.width / 2 - 16))
            return head_x, rect.top - 4
        return int(self.x), rect.top - 8

    def _walk_range(self) -> tuple[float, float]:
        w, _h = self._screen_size()
        half = max(30, self._pet_rect().width // 2)
        lo, hi = half + 10, w - half - 10
        if lo >= hi:
            return w / 2, w / 2
        return lo, hi

    def _pick_walk_target(self) -> None:
        lo, hi = self._walk_range()
        self.target_x = random.uniform(lo, hi) if hi > lo else lo
        self.running = (
            abs(self.target_x - self.x) > self.current_height() * 0.5
            and random.random() < config.RUN_CHANCE
        )

    # --- Внимание и обида ----------------------------------------------------

    @property
    def neglect(self) -> Neglect:
        return Neglect(sum(self.ignored_for >= t for t in config.NEGLECT_THRESHOLDS))

    def _mark_attention(self) -> None:
        """Хозяин проявился: сбросить обиду и вернуть Арыга в спокойное состояние."""
        self.ignored_for = 0.0
        self.neglect_announced = Neglect.CALM
        if self.pet.ignoring:
            self.pet.ignoring = False
            self.say("ignore_apology")
        self.pet.touch()
        if self.state == STATE_RAMPAGE:
            self.state = STATE_PAUSE
            self.state_timer = 0.6
            self.hop_height = 0.0
            self.y = self.floor_y()

    def _update_ignoring(self, dt: float) -> None:
        if self.pet.ignoring:
            # Обида не копит вечную злость: ниже IGNORE_MOOD_FLOOR настроение
            # не падает, а после примирения само возвращается к спокойному.
            self.pet.mood = max(
                config.IGNORE_MOOD_FLOOR,
                self.pet.mood - config.IGNORE_MOOD_DECAY_PER_HOUR * dt / 3600.0,
            )
            return
        if (self.ignored_for >= config.IGNORE_AFTER_HOURS * 3600.0
                and not self.pet.sleeping
                and self.state not in (STATE_DRAG, STATE_FALL, STATE_PANIC)):
            self.pet.ignoring = True
            self.ignore_started = self.anim
            self.say("ignore_mode", seconds=config.SASS_BUBBLE_SECONDS * 1.5)

    def _react_to_neglect(self) -> None:
        level = self.neglect
        if level <= self.neglect_announced:
            return
        self.neglect_announced = level
        if level is Neglect.CALLING:
            self.say("neglect_call")
            return
        if self.state != STATE_RAMPAGE:
            self.rampage_stomps = 0
            self.state = STATE_RAMPAGE
            self.hop_height = 0.0
            self.y = self.floor_y()
            self.anger_until = self.anim + 4.0
        self.next_hop_at = self.anim
        self._rage_quip(level)

    def _rage_quip(self, level: Neglect) -> None:
        self.say("neglect_furious" if level is Neglect.FURIOUS else "neglect_angry")
        self.next_rage_quip_at = self.anim + config.RAMPAGE_QUIP_INTERVAL

    # --- События мыши --------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Возвращает True, если событие съедено (не передавать дальше)."""
        if self.invisible or self.state == STATE_PANIC:
            return False
        t = event.type
        director = getattr(self, "director", None)
        if director and director.blue_screen:
            if (t == pygame.MOUSEBUTTONDOWN and event.button in (1, 2, 3)
                    or t == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                # Let the next tick run the entrance, including its normal setup.
                director.elapsed = director.beats[director.index][1]
            return True
        if t in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.mouse_x, self.mouse_y = event.pos

        if self.menu_open:
            return self._menu_event(event)

        if (t == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.mischief.kind in DISMISS_PHRASES):
            kind = self.mischief.kind
            if self.mischief_stage.dismiss_rect.collidepoint(event.pos):
                self.mischief.finish()
                self.say(DISMISS_PHRASES[kind])
                return True
            # Пока «сбой» на экране, клики по питомцу не должны его таскать.
            if kind in ("bsod", "glitch"):
                return True

        if t == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._on_mouse_down(event.pos)
        if t == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._open_menu(event.pos)
            return True
        if t == pygame.MOUSEBUTTONDOWN and event.button == 4:
            self.step_scale(1)
            return False
        if t == pygame.MOUSEBUTTONDOWN and event.button == 5:
            self.step_scale(-1)
            return False
        if t == pygame.MOUSEBUTTONUP and event.button == 1:
            return self._on_mouse_up(event.pos)
        if t == pygame.MOUSEMOTION and self.state == STATE_DRAG:
            self._drag_move(event.pos, getattr(event, "timestamp", None))
            return True
        return False

    def _on_mouse_down(self, pos: tuple[int, int]) -> bool:
        x, y = pos
        target = self.stage_rect if self.stage_rect is not None else self._pet_rect()
        if not target.collidepoint(x, y):
            if self.other_half is None or not self.other_half.collidepoint(pos):
                return False
            target = self.other_half
        self.touch_bounds = target if self.stage_rect is not None else None
        if self.stage_rect is not None:
            self.x, self.y = target.midbottom
            self.stage_rect = self.other_half = None
        self.resolve_tap()
        self._mark_attention()
        self._begin_drag(x, y)
        return True

    def resolve_tap(self):
        if self.pending_pet and time.monotonic() >= self.pending_pet[0]:
            _, bounds = self.pending_pet
            self.pending_pet = None
            self._petted(bounds)

    def _on_slap(self) -> None:
        self.pet_streak = 0
        self.last_pet_at = None
        self.pet.mood = max(0.0, self.pet.mood - config.SLAP_MOOD_PENALTY)
        self.anger_until = self.anim + config.MAX_SULK_SECONDS
        self.say("slap")
        self.squash = 0.12
        self._feedback("Подзатыльник!", self._pet_rect(), (255, 154, 87))
        self.state = STATE_SULK
        self.state_timer = config.SLAP_SULK_SECONDS
        self.storming = False
        self.leaving_after_slap = True

    def _storm_off(self) -> None:
        """Обида не проходит за 12 секунд: развернуться и уйти за край."""
        self.leaving_after_slap = False
        self.storming = True
        self.say("slap_leave", seconds=2.2)
        width, _ = self._screen_size()
        self.facing = 1 if self.x < width / 2 else -1
        edge = width + self.current_height() * 1.5
        self.target_x = edge if self.facing > 0 else -self.current_height() * 1.5
        self.state = STATE_WALK
        self.state_timer = 0.0
        self.trail.clear()
        self._burst("ВСЁ!", x=self.x + self.facing * 30,
                    y=self._head_top() + 10, small=True)

    def _update_storm(self, dt: float) -> None:
        """Обиженный уход: ровная походка к краю, не подчиняясь гулянию."""
        self.y = self.floor_y()
        self.x += self.facing * config.SLAP_STORM_SPEED * dt
        self.squash = max(0.0, self.squash - dt)
        self.step_dust_timer -= dt
        if self.step_dust_timer <= 0:
            self.step_dust_timer = config.WALK_STEP_DUST_EVERY
            self._spawn_step_dust(self.x - self.facing * 8)
        self.footprint_timer -= dt
        if self.footprint_timer <= 0:
            self.footprint_timer = config.FOOTPRINT_EVERY
            self._spawn_footprint()
        self._update_particles(dt)
        self._update_footprints(dt)
        width, _ = self._screen_size()
        if self.x < -self.current_height() or self.x > width + self.current_height():
            self._leave_screen(config.SLAP_LEAVE_SECONDS)

    def _begin_drag(self, x: int, y: int) -> None:
        self.mischief.finish()
        self.vanishing = False
        self.state = STATE_DRAG
        self.drag_started = False
        self.drag_moved = False
        self.storming = False
        self.leaving_after_slap = False
        self.drag_dx = self.x - x
        self.drag_dy = self.y - y
        self.drag_origin = (float(x), float(y))
        # Время — настоящее: кадры при 2 FPS не должны растягивать бросок,
        # а быстрые события мыши — теряться между кадрами.
        self.drag_samples.clear()
        self._record_drag()
        self.vx = self.vy = 0.0
        self.spin = self.spin_speed = self.stretch = 0.0
        self.settle = 0.0
        self.bounces = 0
        self.trail.clear()
        self.hop_height = 0.0
        self.tossed_offscreen = False
        self.bubble.hide()

    def _on_mouse_up(self, pos: tuple[int, int]) -> bool:
        if self.state == STATE_DRAG:
            moved = (
                math.hypot(pos[0] - self.drag_origin[0], pos[1] - self.drag_origin[1])
                > DRAG_THRESHOLD
            )
            if moved or self.drag_moved:
                if pos != (int(self.x - self.drag_dx), int(self.y - self.drag_dy)):
                    self._drag_move(pos)
                self.pending_pet = None
                self._release()
            else:
                self.resolve_tap()
                if self.touch_bounds is not None and getattr(getattr(self, "director", None), "kind", None):
                    # A tap during flight is affection, not a drop from that height.
                    self.drag_samples.clear()
                    self.state = STATE_PAUSE
                else:
                    self._end_drag()
                if self.pending_pet:
                    self.pending_pet = None
                    self._on_slap()
                else:
                    rect = self.touch_bounds or self._pet_rect()
                    self.pending_pet = time.monotonic() + config.DOUBLE_CLICK_SECONDS, rect.copy()
            self.touch_bounds = None
            return True
        return False

    def _end_drag(self) -> None:
        self.drag_samples.clear()
        self.tossed_offscreen = False
        if self.drag_moved:
            self.manual_placed = True
        if self.y < self.floor_y():
            self.state = STATE_FALL
            self.last_drop_height = 0.0
        else:
            self.state = STATE_PAUSE
            self.state_timer = 0.6

    def _petted(self, bounds=None) -> None:
        now = time.monotonic()
        if self.last_pet_at is None or now-self.last_pet_at>900:
            self.pet_streak = 0
        self.last_pet_at = now
        self.throw_streak = 0
        self.pet_streak = min(3, self.pet_streak+1)
        self.pet.mood = min(100.0, self.pet.mood + config.PETTED_MOOD)
        rect = bounds if bounds is not None else self._pet_rect()
        self._spawn_hearts(max(40, rect.top + 10), config.HEART_COUNT)
        self._feedback("Погладил", rect, (255, 175, 212))
        kind = getattr(getattr(self, "director", None), "kind", None)
        if kind in ("watch", "game", "check"):
            return
        if self.anim < self.anger_until:
            self.anger_until = self.anim
            event = "truce"
        elif self.pet_streak >= 2:
            event = "petted_again"
        else:
            event = "petted"
        self.say(event if event in self.sass.categories else "petted")

    def _record_drag(self, stamp: float | None = None) -> None:
        """Храним короткую историю без копирования списка на каждом движении."""
        now = time.monotonic()
        cutoff = now - config.THROW_KEEP_SECONDS
        samples = self.drag_samples
        while samples and samples[0][0] < cutoff:
            samples.popleft()

        # Wayland передаёт монотонное время, SDL может передать миллисекунды.
        # Запоздалое событие не должно нарушать порядок точек.
        if stamp is None or not cutoff <= stamp <= now:
            stamp = now
        if samples:
            stamp = max(stamp, samples[-1][0])
        samples.append((stamp, self.x, self.y))

    def _drag_move(self, pos: tuple[int, int], stamp: float | None = None) -> None:
        x, y = pos
        self.x = x + self.drag_dx
        self.y = y + self.drag_dy
        self._record_drag(stamp)
        if math.hypot(x - self.drag_origin[0], y - self.drag_origin[1]) > DRAG_THRESHOLD:
            self.drag_moved = True
            if not self.drag_started:
                self.say("dragged")
                self.drag_started = True

    # --- Бросок и падение ----------------------------------------------------

    def _throw_velocity(self) -> tuple[float, float]:
        """Скорость руки в момент отпускания, устойчивая к паузам и лагам.

        Все точки помечены временем получения события, поэтому даже пачка
        событий, разобранная за один кадр, не превращается в ложный «бросок
        на миллион пикселей в секунду». Средняя скорость берётся по короткому
        окну, а самый резкий отрезок — по всему окну удержания: если рука
        успела замереть перед отпусканием, бросок всё равно останется броском.
        """
        if len(self.drag_samples) < 2:
            return 0.0, 0.0
        now = time.monotonic()
        fresh = [s for s in self.drag_samples if s[0] >= now - config.THROW_KEEP_SECONDS]
        if len(fresh) < 2:
            fresh = list(self.drag_samples)[-2:]
        recent = [s for s in fresh if s[0] >= now - config.THROW_SAMPLE_SECONDS]
        if len(recent) < 2:
            recent = fresh[-2:]
        t0, x0, y0 = recent[0]
        t1, x1, y1 = recent[-1]
        dt = t1 - t0
        if dt <= 0:
            vx = vy = 0.0
        else:
            # Слишком короткий интервал — это склейка событий в один кадр,
            # а не реальное движение. Не позволяем ей раздуть скорость.
            span = max(dt, config.THROW_PEAK_MIN_SPAN)
            vx, vy = (x1 - x0) / span, (y1 - y0) / span

        # Резкость руки ищем по окнам не короче THROW_PEAK_MIN_SPAN: одиночный
        # рывок между двумя событиями не должен выглядеть как бросок.
        peak = 0.0
        peak_vx = peak_vy = 0.0
        count = len(fresh)
        # Точки упорядочены. Правая граница окна движется только вперёд.
        j = 1
        for i in range(count - 1):
            j = max(j, i + 1)
            while j + 1 < count and fresh[j + 1][0] - fresh[i][0] <= config.THROW_PEAK_WINDOW:
                j += 1
            step = fresh[j][0] - fresh[i][0]
            if step < config.THROW_PEAK_MIN_SPAN:
                continue
            sx = (fresh[j][1] - fresh[i][1]) / step
            sy = (fresh[j][2] - fresh[i][2]) / step
            value = math.hypot(sx, sy)
            if value > peak:
                peak, peak_vx, peak_vy = value, sx, sy
        if peak >= config.STRONG_THROW_SPEED:
            # Сохраняем сторону общего движения: жест вправо не должен
            # превратиться в бросок влево из-за одного рывка назад.
            if (peak_vx < 0) != (vx < 0) and abs(vx) > 1:
                peak_vx = -peak_vx
            vx, vy = peak_vx, peak_vy

        speed = math.hypot(vx, vy)
        if speed > config.MAX_THROW_SPEED:
            k = config.MAX_THROW_SPEED / speed
            vx, vy = vx * k, vy * k
        return vx, vy

    def _release(self) -> None:
        self.vx, self.vy = self._throw_velocity()
        self.drag_samples.clear()
        self.state = STATE_FALL
        height = self.floor_y() - self.y
        self.last_drop_height = height
        self.bounces = 0
        self.spin = 0.0
        self.stretch = 0.0
        self.trail.clear()
        self.trail_timer = 0.0
        self.throw_absence = 0.0

        # Сила броска зависит от скорости руки, а не от того, где Арыга
        # схватили. Поэтому бросок из центра экрана уносит его так же, как
        # бросок у края — раньше проверка требовала стоять в outer 42%.
        speed = math.hypot(self.vx, self.vy)
        strong = (
            speed >= config.STRONG_THROW_SPEED
            and abs(self.vx) >= config.STRONG_THROW_HORIZONTAL
        )
        self.tossed_offscreen = strong
        self.manual_placed = bool(self.drag_moved) and not strong
        if strong:
            # Даём заметную дугу даже при горизонтальном флике: иначе Арыг
            # чиркал бы по полу и останавливался раньше края экрана.
            lift = min(config.THROW_LIFT_MAX, max(config.THROW_LIFT_MIN, abs(self.vy)))
            self.vy = -lift
            self.spin_speed = max(
                -config.TOSS_SPIN_MAX,
                min(config.TOSS_SPIN_MAX, -self.vx * 0.6),
            )
            self._spawn_dust(self.x, 8, y=self.y - 4)
            self._burst("ВЖУХ!", x=self.x, y=self._head_top(), small=True)
            self.say("thrown_away")
        else:
            self.spin_speed = max(
                -config.FALL_SPIN_MAX,
                min(config.FALL_SPIN_MAX, -self.vx * config.FALL_SPIN_PER_VX),
            )
            if height > config.DROP_SAY_HEIGHT:
                self._spawn_dust(self.x, 5, y=self.y - 4)
                self.say("dropped")

    def _land(self) -> None:
        speed = abs(self.vy)
        if speed > 420 and self.bounces < config.MAX_BOUNCES:
            self.vy = -self.vy * config.BOUNCE_RESTITUTION
            self.vx *= 0.6
            self.y = self.floor_y()
            self.squash = config.LAND_SQUASH_SECONDS
            self._spawn_dust(self.x, config.DUST_COUNT)
            self.spin_speed *= -0.5
            self.bounces += 1
            return
        self.y = self.floor_y()
        self.vy = 0.0
        self.vx = 0.0
        self.squash = config.LAND_SQUASH_SECONDS
        self.state = STATE_PAUSE
        self.state_timer = random.uniform(*config.WALK_PAUSE_RANGE)
        self._spawn_dust(self.x, config.DUST_COUNT)
        if self.last_drop_height > config.BURST_MIN_HEIGHT:
            self._burst()
        self.settle = config.FALL_SETTLE_SECONDS
        self.spin_speed = 0.0
        self.stretch = 0.0
        self.trail.clear()
        self.bounces = 0
        if self.last_drop_height > config.DROP_SAY_HEIGHT:
            self.say("landed")

    def _leave_screen(self, absence=None) -> None:
        """Спрайт полностью ушёл за край: погасить его и устроить перерыв."""
        width, _ = self._screen_size()
        exit_x = max(8, min(width - 8, self.x))
        exit_y = max(8, min(self.floor_y(), self.y))
        self.tossed_offscreen = False
        self.storming = False
        self.leaving_after_slap = False
        self.pet_streak = 0
        self.throw_streak = self.throw_streak + 1 if absence is None else 0
        bounds = absence or config.THROW_OFFSCREEN_SECONDS
        self.throw_absence = random.uniform(*bounds)
        self.invisible = True
        self.vanishing = False
        self.vanish_remaining = bounds[0]
        self.vx = self.vy = 0.0
        self.spin = self.spin_speed = self.stretch = 0.0
        self.trail.clear()
        self.bubble.hide()
        self.state = STATE_PAUSE
        self.state_timer = 0.5
        self.y = self.floor_y()
        self.x = random.uniform(*self._walk_range())
        self._spawn_dust(exit_x, 16, y=exit_y)
        self._burst("ПУФ!", x=exit_x, y=exit_y, small=True)
        self._spawn_dust(exit_x, 8, y=exit_y)

    def _return_from_throw(self) -> None:
        """Перерыв кончился: вернуться с края, а не появиться из воздуха."""
        self.throw_absence = 0.0
        self.returned_from_throw = True
        self.invisible = False
        lo, hi = self._walk_range()
        self.x = random.uniform(lo, hi)
        self.y = self.floor_y()
        self.facing = random.choice((-1, 1))
        self.state = STATE_HOP
        self._start_hop(random.uniform(*config.VANISH_HOP_HEIGHT))
        self.say_ambient("return_from_throw")
        self._burst("ТА-ДА!", y=self.floor_y() - 46)

    # --- Частицы, вспышки, следы ---------------------------------------------

    def _particle(self, x, y, vx, vy, life, color, size, kind) -> None:
        self.particles.append([x, y, vx, vy, life, color, size, kind, 0.0])

    def _spawn_dust(self, x: float, count: int, y: float | None = None) -> None:
        y = self.floor_y() - 3 if y is None else y
        for _ in range(count):
            self._particle(
                x + random.uniform(-14, 14), y,
                random.uniform(-170, 170), random.uniform(-150, -40),
                random.uniform(0.35, 0.8), random.choice(DUST_COLORS),
                random.choice((2, 3, 4)), P_DUST,
            )
        self._trim_particles()

    def _spawn_step_dust(self, x: float) -> None:
        self._particle(
            x, self.floor_y() - 2,
            -self.facing * random.uniform(10, 40), random.uniform(-40, -15),
            random.uniform(0.25, 0.45), random.choice(DUST_COLORS), 2, P_DUST,
        )
        self._trim_particles()

    def _spawn_hearts(self, y: float, count: int) -> None:
        for _ in range(count):
            self._particle(
                self.x + random.uniform(-20, 20), y + random.uniform(-10, 10),
                0.0, random.uniform(-55, -35), random.uniform(0.9, 1.4),
                None, 0, P_HEART,
            )
        self._trim_particles()

    def _trim_particles(self) -> None:
        if len(self.particles) > config.PARTICLE_MAX:
            self.particles = self.particles[-config.PARTICLE_MAX:]

    def _update_particles(self, dt: float) -> None:
        floor = self.floor_y() - 2
        alive = []
        for p in self.particles:
            kind = p[7]
            p[8] += dt
            p[4] -= dt
            if kind == P_HEART:
                p[0] += math.sin(p[8] * 7.0) * 14 * dt
                p[1] += p[3] * dt
            else:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[3] += config.PARTICLE_GRAVITY * dt
                if p[1] > floor:
                    p[1] = floor
                    p[3] *= -0.3
                    p[2] *= 0.7
            if p[4] > 0:
                alive.append(p)
        self.particles = alive
        for burst in self.bursts:
            burst["age"] += dt
        self.bursts = [b for b in self.bursts if b["age"] < b["life"]]

    def _burst(self, word=None, x=None, y=None, small=False) -> None:
        self.bursts.append({
            "x": int(self.x if x is None else x),
            "y": int(self.floor_y() - self.current_height() * 0.6 if y is None else y),
            "text": word or random.choice(BURST_WORDS),
            "age": 0.0, "life": 0.55 if small else 0.75, "small": small,
        })

    def _draw_particles(self, surface) -> None:
        for x, y, _vx, _vy, _life, color, size, kind, _age in self.particles:
            if kind == P_HEART:
                surface.blit(self._heart, self._heart.get_rect(center=(int(x), int(y))))
            else:
                pygame.draw.rect(surface, color, (int(x), int(y), size, size))

    def _feedback(self, word, rect, color):
        self.bursts = [b for b in self.bursts if "color" not in b]
        self.bursts.append(dict(text=word, x=rect.centerx, y=rect.bottom - 12,
                                color=color, age=0., life=1.25))

    def _draw_bursts(self, surface) -> None:
        for b in self.bursts:
            t = b["age"] / b["life"]
            if "color" in b:
                ink = (44, 25, 32)
                label = self.font_small_burst.render(b["text"], True, ink)
                box = label.get_rect(center=(b["x"], b["y"] - round(t * 12))).inflate(18, 10)
                box.clamp_ip(surface.get_rect().inflate(-8, -8))
                pygame.draw.rect(surface, b["color"], box, border_radius=8)
                pygame.draw.rect(surface, ink, box, 2, border_radius=8)
                surface.blit(label, label.get_rect(center=box.center))
                continue
            pop = min(1.0, b["age"] * 12) * (1.0 - max(0.0, t - 0.6) / 0.4)
            r = int((20 if b.get("small") else 38) * pop)
            if r < 3:
                continue
            pts = []
            for i in range(16):
                ang = i * math.pi / 8
                rad = r if i % 2 == 0 else r * 0.55
                pts.append((b["x"] + math.cos(ang) * rad * 1.3,
                            b["y"] + math.sin(ang) * rad * 0.8))
            pygame.draw.polygon(surface, (255, 222, 80), pts)
            pygame.draw.polygon(surface, (60, 40, 20), pts, 3 if not b.get("small") else 2)
            font = self.font_small_burst if b.get("small") else self.font_burst
            img = font.render(b["text"], True, (60, 40, 20))
            surface.blit(img, img.get_rect(center=(b["x"], b["y"])))

    def _spawn_footprint(self) -> None:
        self.footprints.append([self.x - self.facing * 8, self.floor_y(), 0.0])
        if len(self.footprints) > config.FOOTPRINT_MAX:
            self.footprints = self.footprints[-config.FOOTPRINT_MAX:]

    def _update_footprints(self, dt: float) -> None:
        for print_ in self.footprints:
            print_[2] += dt
        self.footprints = [p for p in self.footprints if p[2] < config.FOOTPRINT_LIFETIME]

    def _draw_footprints(self, surface) -> None:
        for x, y, age in self.footprints:
            left = 1.0 - age / config.FOOTPRINT_LIFETIME
            value = int(80 * left)
            if value <= 2:
                continue
            color = (value, value, value)
            pygame.draw.ellipse(surface, color, (int(x) - 5, int(y) - 3, 10, 4))

    # --- Походка, взгляд, живость -------------------------------------------

    def _walk_step(self, dt: float) -> None:
        # Скорость берём с той же морды, что видит игрок: временная злость
        # ускоряет походку, затяжная обида — нет.
        speed = config.WALK_SPEED_ANGRY if self._expression_mood() is Mood.ANGRY else config.WALK_SPEED
        if self.running:
            speed = config.RUN_SPEED
        if self.storming:
            speed = config.SLAP_STORM_SPEED
        dx = self.target_x - self.x
        if self.storming:
            width, _ = self._screen_size()
            if self.x < -self.current_height() or self.x > width + self.current_height():
                self._leave_screen(config.SLAP_LEAVE_SECONDS)
                return
        if abs(dx) <= speed * dt:
            self.x = self.target_x
            self.state = STATE_PAUSE
            self.state_timer = random.uniform(*config.WALK_PAUSE_RANGE)
            return
        self.facing = 1 if dx > 0 else -1
        self.x += (speed if dx > 0 else -speed) * dt
        self.step_dust_timer -= dt
        if self.step_dust_timer <= 0:
            self.step_dust_timer = config.WALK_STEP_DUST_EVERY
            self._spawn_step_dust(self.x - self.facing * 8)
        self.footprint_timer -= dt
        if self.footprint_timer <= 0:
            self.footprint_timer = config.FOOTPRINT_EVERY
            self._spawn_footprint()

    def _look_around(self, dt: float) -> None:
        self.look_timer -= dt
        if self.look_timer <= 0:
            self.look_timer = random.uniform(*config.LOOK_AROUND_RANGE)
            if random.random() < 0.6:
                self.facing *= -1

    def _start_hop(self, height: float) -> None:
        self.hop_height = min(height, self.floor_y() * 0.28)
        self.hop_elapsed = 0.0
        self._spawn_dust(self.x, 5)

    def _advance_hop(self, dt: float) -> bool:
        self.hop_elapsed += dt
        progress = min(1.0, self.hop_elapsed / config.DESKTOP_HOP_SECONDS)
        self.y = self.floor_y() - self.hop_height * 4 * progress * (1 - progress)
        if progress < 1:
            return False
        self.hop_height = 0.0
        self.squash = config.LAND_SQUASH_SECONDS
        self._spawn_dust(self.x, config.DUST_COUNT)
        return True

    def _dash_step(self, dt: float, speed: float) -> None:
        lo, hi = self._walk_range()
        self.x += self.facing * speed * dt
        if self.x <= lo or self.x >= hi:
            self.x = min(hi, max(lo, self.x))
            self.facing = 1 if self.x <= lo else -1

    def _rampage_step(self, dt: float) -> None:
        level = self.neglect
        if level < Neglect.ANGRY:
            if not self.hop_height or self._advance_hop(dt):
                self.state = STATE_PAUSE
                self.state_timer = 0.4
            return

        intensity = level - Neglect.ANGRY
        self._dash_step(dt, config.RAMPAGE_SPEED[intensity])
        if self.anim >= self.next_rage_quip_at:
            self._rage_quip(level)
        if not self.hop_height and self.anim >= self.next_hop_at:
            self._start_hop(config.RAMPAGE_HOP_HEIGHT[intensity])
            self.next_hop_at = self.anim + config.RAMPAGE_HOP_INTERVAL[intensity]

        if self.hop_height:
            if self._advance_hop(dt):
                self.rampage_stomps += 1
                if self.rampage_stomps >= 3:
                    self.state = STATE_PAUSE
                    self.state_timer = 1.0
                self._burst(
                    "БА-БАМ!" if level is Neglect.FURIOUS else "ТОП!",
                    y=self.floor_y() - 36,
                )
                if level is Neglect.FURIOUS and self.rampage_stomps % 2 == 0:
                    self._burst("ТЬФУ!", x=self.x + self.facing * 34,
                                y=self._head_top() + 30, small=True)
        else:
            self.step_dust_timer -= dt
            if self.step_dust_timer <= 0:
                self.step_dust_timer = config.WALK_STEP_DUST_EVERY / 2
                self._spawn_step_dust(self.x - self.facing * 8)

    def _start_cursor_chase(self) -> None:
        self.state = STATE_CURSOR
        self.cursor_chase_remaining = config.CURSOR_CHASE_SECONDS
        self.say("cursor_chase")

    def _cursor_step(self, dt: float) -> None:
        mx, _my = self._mouse_pos()
        lo, hi = self._walk_range()
        target = min(hi, max(lo, float(mx)))
        dx = target - self.x
        if abs(dx) > config.CURSOR_CHASE_STOP_DISTANCE:
            self.facing = 1 if dx > 0 else -1
            step = min(abs(dx) - config.CURSOR_CHASE_STOP_DISTANCE, config.RUN_SPEED * dt)
            self.x += (1 if dx > 0 else -1) * step
            self.step_dust_timer -= dt
            if self.step_dust_timer <= 0:
                self.step_dust_timer = config.WALK_STEP_DUST_EVERY
                self._spawn_step_dust(self.x - self.facing * 8)
                self._spawn_footprint()
        self.cursor_chase_remaining -= dt
        if self.cursor_chase_remaining <= 0:
            self.state = STATE_PAUSE
            self.state_timer = 1.0

    # --- Меню правого клика --------------------------------------------------

    def _autostart_on(self) -> bool:
        if self.platform is None:
            return False
        try:
            return bool(self.platform.is_autostart())
        except Exception:
            return False

    def _open_menu(self, pos: tuple[int, int]) -> None:
        self.menu_open = True
        self.mischief.finish()
        self._build_menu(pos)

    def _build_menu(self, pos: tuple[int, int]) -> None:
        checked = self._autostart_on()
        items: list[tuple[str, str] | None] = [
            ("Арыг больше  (+)", MENU_BIGGER),
            ("Арыг меньше  (−)", MENU_SMALLER),
            None,
            ("Уложить спать / разбудить", MENU_SLEEP),
            ("Характер: " + self.behavior.mode, "intensity"),
            None,
            (("Автозапуск: вкл" if checked else "Автозапуск: выкл"), MENU_AUTOSTART),
        ]
        if hasattr(self, "director"):
            items.append(("Уйти на полчаса", "nap"))
        if config.DEV_MODE:
            items += [None, ("Новый Арыг", MENU_RESET)]
        items += [None, ("Выход", MENU_EXIT)]

        pad = config.MENU_PAD
        row_h = config.MENU_ROW_H
        text_w = max(
            (self.font_menu.size(item[0])[0] for item in items if item is not None),
            default=0,
        )
        width = max(config.MENU_WIDTH, text_w + 2 * pad + 30)
        height = sum(row_h if item else row_h // 2 for item in items) + 2 * pad
        w, h = self._screen_size()
        x = min(max(0, int(pos[0])), max(0, w - width))
        y = min(max(0, int(pos[1])), max(0, h - height))
        self.menu_rect = pygame.Rect(x, y, width, height)

        self.menu_rects = []
        row_y = y + pad
        for item in items:
            if item is None:
                row_y += row_h // 2
                continue
            label, action = item
            rect = pygame.Rect(x + pad, row_y, width - 2 * pad, row_h)
            self.menu_rects.append((rect, action, label, checked and action == MENU_AUTOSTART))
            row_y += row_h

    def _menu_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action, _label, _checked in self.menu_rects:
                if rect.collidepoint(event.pos):
                    self.menu_open = False
                    self._menu_action(action)
                    return True
            self.menu_open = False
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.menu_open = False
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.menu_open = False
            return True
        return True

    def _menu_action(self, action: str) -> None:
        if action == "nap":
            self.director.nap()
            self.invisible = True
        elif action == "intensity":
            modes = list(MODES)
            self.behavior.mode = modes[(modes.index(self.behavior.mode) + 1) % len(modes)]
            self.intensity = self.behavior.mode
            self.save()
            for tier in self.behavior.due:
                self.behavior.due[tier] = self.behavior.clock + self.behavior.delay(tier)
        elif action == MENU_BIGGER:
            self.step_scale(1)
        elif action == MENU_SMALLER:
            self.step_scale(-1)
        elif action == MENU_SLEEP:
            self.pet.sleeping = not self.pet.sleeping
            self._mark_attention()
            self.say("went_to_sleep" if self.pet.sleeping else "woken_up")
        elif action == MENU_AUTOSTART:
            self._toggle_autostart()
        elif action == MENU_RESET:
            self.reset_pet()
        elif action == MENU_EXIT:
            self._request_exit()

    def _toggle_autostart(self) -> None:
        if self.platform is None:
            return
        try:
            enabled = self.platform.toggle_autostart()
        except Exception:
            return
        self.say("autostart_on" if enabled else "autostart_off")

    def _request_exit(self) -> None:
        """Честный выход: короткая паника, затем процесс действительно завершается."""
        if self.exit_requested:
            return
        if self.state == STATE_PANIC:
            self.exit_requested = True
            if self.exit_cb:
                self.exit_cb()
            return
        self.mischief.finish()
        self.menu_open = False
        self.bubble.hide()
        self.storming = self.leaving_after_slap = False
        self.throw_absence = 0.
        self.returned_from_throw = False
        self.state = STATE_PANIC
        self.panic_timer = config.PANIC_EXIT_SECONDS
        self.say("exit_drama", seconds=config.PANIC_EXIT_SECONDS)
        self._burst("НЕ ХОЧУ!", y=self._head_top())

    def reset_pet(self) -> None:
        super().reset_pet()
        self.pet.sleeping = False
        self._mark_attention()
        if self.state not in (STATE_DRAG, STATE_FALL, STATE_PANIC):
            self.state = STATE_PAUSE
            self.state_timer = 0.5
            self.hop_height = 0.0
            self.y = self.floor_y()

    # --- Главный тик ---------------------------------------------------------

    def update(self, dt: float) -> None:
        self.resolve_tap()
        elapsed = max(0.0, dt)
        if not self.pet.sleeping and self.state not in (STATE_DRAG, STATE_PANIC):
            self.ignored_for += dt
        self.bubble.pointer = self._mouse_pos()
        super().update(dt)

        if self.storming:
            self._update_storm(elapsed)
            return

        # Перерыв после сильного броска. Тикаем реальным dt: пока Арыг
        # отсутствует, окно рисуется редко (2 кадра/с), и игровые 0.05 с
        # растянули бы отсутствие на минуты.
        if self.throw_absence > 0:
            self.throw_absence = max(0.0, self.throw_absence - elapsed)
            self.invisible = True
            self.bubble.hide()
            self.squash = max(0.0, self.squash - elapsed)
            self._update_particles(elapsed)
            self._update_footprints(elapsed)
            if self.throw_absence <= 0:
                self._return_from_throw()
            return

        dt = min(dt, 0.05)
        self._update_ignoring(dt)
        self.squash = max(0.0, self.squash - dt)
        self._update_particles(dt)
        self._update_footprints(dt)

        if self.menu_open:
            return

        if self.state == STATE_PANIC:
            self.panic_timer -= dt
            if self.panic_timer <= 0 and not self.exit_requested:
                self.exit_requested = True
                if self.exit_cb:
                    self.exit_cb()
            return

        grounded = self.state in (STATE_WALK, STATE_PAUSE)
        speaking = self.bubble.visible and grounded and not self.pet.sleeping
        if not self.invisible and not self.vanishing and not self.pet.sleeping:
            pointer = self.bubble.pointer
            rect = self._pet_rect()
            ready = grounded and not speaking and not self.mischief.kind
            beat = self.behavior.tick(elapsed, self.pet.mood, rect.inflate(90, 70).collidepoint(pointer),
                                      rect.collidepoint(pointer), ready)
            if beat:
                action, line = beat
                if action == "speak":
                    self.state = STATE_PAUSE
                    self.bubble.show(line)
                    return
                if action == "flee":
                    lo, hi = self._walk_range()
                    self.facing = 1 if pointer[0] <= self.x else -1
                    self.running = True
                    self.target_x = hi if self.facing > 0 else lo
                    self.state = STATE_WALK
                elif action == "look":
                    self.facing = 1 if pointer[0] >= self.x else -1
                    self.state = STATE_PAUSE
                    self.state_timer = 1.4
                elif action == "hop":
                    self.state = STATE_HOP
                    self._start_hop(18)
                elif action == "depart":
                    self.vanish_timer = 0
                elif action == "chaos":
                    self.mischief.bag.append("twin")
                    self.mischief.remaining = 0
        if speaking and self.neglect <= self.neglect_announced and not self.invisible and not self.mischief.kind:
            return
        if self._update_disappearing(elapsed):
            return

        available = (
            not self.pet.sleeping
            and not self.vanishing
            and self.state not in (STATE_DRAG, STATE_FALL, STATE_RAMPAGE,
                                   STATE_CURSOR, STATE_PANIC)
        )
        started = self.mischief.update(dt, available and (bool(self.mischief.kind) or not self.bubble.visible))
        if started:
            self.bubble.hide()
            if started == "note":
                self.mischief_stage.text = self.sass.on_event("mischief_note")
            else:
                self.say("mischief_" + started)
        if self.mischief.kind:
            self.y = self.floor_y()
            self.hop_height = 0.0
            self.state = STATE_PAUSE
            self.state_timer = 0.6
            return

        if self.settle > 0:
            self.settle -= dt
            self.spin *= math.exp(-14.0 * dt)
            if self.settle <= 0:
                self.spin = 0.0

        if self.pet.sleeping:
            if self.state not in (STATE_SLEEP, STATE_DRAG, STATE_FALL):
                self.state = STATE_SLEEP
                self.hop_height = 0.0
                self.y = self.floor_y()
                self.trail.clear()
                self.vx = self.vy = 0.0
                self.say("went_to_sleep")
            if self.state == STATE_SLEEP:
                self.mumble_timer -= dt
                if self.mumble_timer <= 0:
                    self.mumble_timer = random.uniform(*config.SLEEP_TALK_RANGE)
                    self.say("sleep_talk", seconds=config.SLEEP_TALK_SECONDS)
                return
        elif self.state == STATE_SLEEP:
            self.state = STATE_PAUSE
            self.state_timer = 1.0

        if self.state == STATE_DRAG:
            pos = self._mouse_pos()
            if pos != (int(self.x - self.drag_dx), int(self.y - self.drag_dy)):
                self._drag_move(pos)
            if not self._mouse_pressed()[0]:
                self._on_mouse_up(pos)
                return
            self._record_drag()
            return

        if self.state == STATE_FALL:
            self.vy += config.GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.spin += self.spin_speed * dt
            self.stretch = min(config.FALL_STRETCH_MAX, abs(self.vy) / 3200.0)
            speed = math.hypot(self.vx, self.vy)
            self.trail_timer -= dt
            if self.trail_timer <= 0 and speed > 300:
                self.trail_timer = config.FALL_TRAIL_EVERY
                self.trail.append((self.x, self.y, self.spin))
                self.trail = self.trail[-config.TOSS_TRAIL_MAX:]
            w, _h = self._screen_size()
            half = max(20, self._pet_rect().width // 2)
            if self.tossed_offscreen:
                # Координаты не зажимаем: Арыг должен реально улететь за
                # край. Пол — не стена, а трамплин: горизонтальная скорость
                # сохраняется, поэтому даже низкий бросок доходит до края.
                if self.y >= self.floor_y():
                    self.y = self.floor_y()
                    self.vy = -max(config.TOSS_BOUNCE_LIFT, abs(self.vy) * 0.5)
                    self.vx *= config.TOSS_BOUNCE_KEEP
                    self.bounces += 1
                    self.squash = config.LAND_SQUASH_SECONDS
                    self._spawn_dust(self.x, 10)
                    if self.bounces <= 2:
                        self._burst("ХРЯСЬ!", y=self.floor_y() - 30)
                fully_out = self.x + half < 0 or self.x - half > w
                if fully_out:
                    self._leave_screen()
                return
            if self.x < half:
                self.x = half
                self.vx = abs(self.vx) * 0.5
            elif self.x > w - half:
                self.x = w - half
                self.vx = -abs(self.vx) * 0.5
            if self.y >= self.floor_y():
                self._land()
            return

        if self.state in (STATE_WALK, STATE_PAUSE, STATE_DANCE, STATE_STRETCH):
            self._react_to_neglect()

        if self.state == STATE_RAMPAGE:
            self._rampage_step(dt)
            return

        if self.state == STATE_CURSOR:
            self._cursor_step(dt)
            return

        if self.state == STATE_HOP:
            self._dash_step(dt, config.RUN_SPEED if self.running else config.WALK_SPEED)
            if self._advance_hop(dt):
                self.state = STATE_PAUSE
                self.state_timer = 0.4
            return

        if (self.state in (STATE_WALK, STATE_PAUSE)
                and self.anim >= self.next_hop_at):
            self.state = STATE_HOP
            self.next_hop_at = self.anim + random.uniform(*config.DESKTOP_HOP_INTERVAL)
            self._start_hop(config.DESKTOP_HOP_HEIGHT)
            self.say_ambient("desktop_hop")
            return

        if self.state == STATE_PAUSE:
            self.state_timer -= dt
            self._look_around(dt)
            if self.state_timer <= 0:
                self._pick_walk_target()
                self.state = STATE_WALK
        elif self.state == STATE_WALK:
            self._walk_step(dt)
        elif self.state == STATE_SULK:
            self.state_timer -= dt
            if self.state_timer <= 0:
                if self.leaving_after_slap:
                    self._storm_off()
                else:
                    self.state = STATE_PAUSE
                    self.state_timer = 1.0
        elif self.state == STATE_DANCE:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = STATE_PAUSE
                self.state_timer = 1.0
        elif self.state == STATE_STRETCH:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = STATE_PAUSE
                self.state_timer = 1.0

        # Потягивается, когда давно не тянулся.
        self.stretch_timer -= dt
        if self.stretch_timer <= 0:
            self.stretch_timer = random.uniform(*config.STRETCH_INTERVAL)
            if self.state in (STATE_PAUSE, STATE_WALK):
                self.state = STATE_STRETCH
                self.state_timer = config.STRETCH_SECONDS
                self.say_ambient("stretch")

        # Танец: музыка в системе или очень хорошее настроение.
        if self.state in (STATE_WALK, STATE_PAUSE):
            self.music_check_timer -= dt
            if (not hasattr(self, "director") and self.platform is not None and self.music_check_timer <= 0.0
                    and random.random() < config.MUSIC_DANCE_CHANCE):
                self.music_check_timer = config.MUSIC_CHECK_COOLDOWN
                try:
                    if self.platform.is_music_playing():
                        self.state = STATE_DANCE
                        self.state_timer = config.MUSIC_DANCE_SECONDS
                        self.say("dance_music")
                        return
                except Exception:
                    pass
            if self.pet.mood > 90 and random.random() < config.DANCE_CHANCE_PER_SECOND * dt:
                self.state = STATE_DANCE
                self.state_timer = 3.0
                self.say_ambient("dance")

        # Погоня за курсором — короткая и безобидная.
        if self.state in (STATE_WALK, STATE_PAUSE):
            self.cursor_timer -= dt
            if self.cursor_timer <= 0:
                self.cursor_timer = random.uniform(*config.CURSOR_CHASE_INTERVAL)
                if random.random() < 0.6:
                    self._start_cursor_chase()

    def _update_disappearing(self, dt: float) -> bool:
        """Прятки: короткое исчезновение и возвращение в другом месте."""
        if self.mischief.kind:
            return False
        if self.invisible:
            self.bubble.hide()
            self.vanish_remaining -= dt
            if self.vanish_remaining > 0:
                return True
            self.invisible = False
            lo, hi = self._walk_range()
            self.x = random.uniform(lo, hi)
            self.y = self.floor_y()
            self.facing = random.choice((-1, 1))
            self.state = STATE_HOP
            self._start_hop(random.uniform(*config.VANISH_HOP_HEIGHT))
            self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
            if self.first_appearance:
                self.first_appearance = False
                self.state = STATE_PAUSE
                self.state_timer = 2.0
                self.hop_height = 0.0
                self.y = self.floor_y()
                self.say_ambient("first_appearance")
            else:
                self._burst("ТА-ДА!", y=self.floor_y() - 46)
                self.say_ambient("reappear")
            return False

        if self.vanishing:
            if self.pet.sleeping or self.state in (STATE_DRAG, STATE_FALL, STATE_PANIC):
                self.vanishing = False
                self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
                return False
            self.vanish_remaining -= dt
            progress = max(0., 1 - self.vanish_remaining / config.VANISH_WARNING_SECONDS)
            self.x = self.depart_x + (self.depart_target - self.depart_x) * min(1., progress)
            if self.vanish_remaining <= 0:
                self.vanishing = False
                self.invisible = True
                self.vanish_remaining = random.uniform(*config.VANISH_DURATION)
                self.bubble.hide()
                return True
            return True

        self.vanish_timer -= dt
        can_vanish = (
            self.vanish_timer <= 0
            and not self.pet.sleeping
            and not self.menu_open
            and self.state not in (STATE_DRAG, STATE_FALL, STATE_PANIC, STATE_CURSOR)
        )
        if not can_vanish:
            return False
        self.vanishing = True
        self.depart_x = self.x
        width, _ = self._screen_size()
        self.facing = -1 if self.x < width / 2 else 1
        self.depart_target = -self._pet_rect().width if self.facing < 0 else width + self._pet_rect().width
        self.state = STATE_PAUSE
        self.vanish_remaining = config.VANISH_WARNING_SECONDS
        self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
        self.say_ambient("disappear")
        return False

    # --- Рисование -----------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))   # чистый чёрный = прозрачный (цветовой ключ окна)
        if self.invisible:
            return
        self._draw_footprints(surface)
        self._draw_particles(surface)
        if not self.mischief_stage.draw_pet(surface, self):
            self._draw_pet(surface)
        anchor = self._bubble_anchor()
        self.bubble.draw(surface, anchor, max_width=min(360, surface.get_width() - 20))
        self.mischief_stage.draw_props(surface, self)
        self._draw_bursts(surface)
        if self.menu_open:
            self._draw_menu(surface)

    def _draw_pet(self, surface: pygame.Surface) -> None:
        if self.stage_pose and not self.pet.sleeping:
            from aregagochi.ui.actor import draw_actor
            outfit, scale, facing = self.stage_pose
            draw_actor(surface, self, self.x, self.y, outfit=outfit, scale=scale,
                       facing=facing, angle=self.spin, squash=self.squash, support="floor")
            if self.state == STATE_DRAG:
                self.stage_rect = None
            return
        rect = self._pet_rect()
        if self.lying():
            self._draw_sleeping(surface, rect)
            return
        state = self._expression_mood()
        bob = 0
        angle = self.spin
        if self.state in (STATE_WALK, STATE_RAMPAGE, STATE_CURSOR):
            fast = self.running or self.state in (STATE_RAMPAGE, STATE_CURSOR)
            bob = 0 if self.hop_height else int(
                config.WALK_HOP_PX
                * abs(math.sin(self.anim * config.WALK_HOP_RATE * (1.7 if fast else 1)))
            )
            angle -= self.facing * config.WALK_LEAN_DEG * (3 if fast else 1)
        elif self.state == STATE_HOP:
            angle -= self.facing * 8 * math.sin(
                self.hop_elapsed / config.DESKTOP_HOP_SECONDS * math.pi
            )
        elif self.state == STATE_DANCE:
            bob = int(8 * abs(math.sin(self.anim * 9)))
            angle += 6 * math.sin(self.anim * 9)
        elif self.state == STATE_SULK:
            bob = 4
            angle -= 4
        elif self.state == STATE_PANIC:
            bob = int(3 * math.sin(self.anim * 40))
            angle += 5 * math.sin(self.anim * 33)
        else:
            bob = 1 if math.sin(self.anim * config.BREATH_RATE) > 0 else 0
        if state is Mood.ANGRY and self.state in (STATE_PAUSE, STATE_WALK):
            bob += random.randint(0, config.ANGRY_JITTER_PX)

        raging = self.state == STATE_RAMPAGE and self.neglect >= Neglect.ANGRY
        # Испуганная морда — на весь полёт, а не только на панику выхода.
        img = self.portrait(startled=self.state in (STATE_PANIC, STATE_FALL))
        if raging and self.sprite is not None:
            img = self.expressions.get("rage", self.tinted[Mood.ANGRY])
            self._draw_rage_motion(surface, rect)
        if img is not None:
            if self.facing < 0:
                img = self._flipped(img)

            self._draw_floor_shadow(surface, rect)

            if self.state == STATE_FALL:
                for gx, gy, gspin in self.trail:
                    ghost = self._ghost(img)
                    if abs(gspin) > 0.5:
                        ghost = pygame.transform.rotate(ghost, gspin)
                    surface.blit(ghost, ghost.get_rect(midbottom=(int(gx), int(gy) + bob)))
                self._draw_speed_lines(surface, rect)

            if self.stretch > 0.01:
                img = pygame.transform.smoothscale(
                    img,
                    (max(4, int(img.get_width() * (1.0 - 0.4 * self.stretch))),
                     int(img.get_height() * (1.0 + self.stretch))),
                )
            if self.state == STATE_STRETCH:
                img = pygame.transform.smoothscale(
                    img, (int(img.get_width() * 0.94), int(img.get_height() * 1.08))
                )
            if self.squash > 0:
                k = 1.0 - 0.25 * (self.squash / config.LAND_SQUASH_SECONDS)
                new_h = max(8, int(img.get_height() * k))
                new_w = int(img.get_width() * (1.0 + 0.5 * (1 - k)))
                img = pygame.transform.smoothscale(img, (new_w, new_h))
            if abs(angle) > 0.3:
                img = pygame.transform.rotate(img, angle)
            r = img.get_rect()
            r.midbottom = (rect.centerx, rect.bottom + bob)
            surface.blit(img, r)
        else:
            self._draw_shapes(surface, rect.centerx, int(rect.bottom) + bob, self.scale)

        if self.pet.sleeping:
            self._draw_zzz(surface, rect.right - 10, rect.top)

    def _draw_rage_motion(self, surface, rect: pygame.Rect) -> None:
        color = (255, 173, 99) if self.neglect is Neglect.FURIOUS else (224, 113, 86)
        edge = rect.left - 9 if self.facing > 0 else rect.right + 9
        for i, fraction in enumerate((0.28, 0.46, 0.66)):
            x = edge - self.facing * int((self.anim * 110 + i * 15) % 32)
            y = rect.top + int(rect.height * fraction)
            pygame.draw.line(surface, color, (x, y), (x - self.facing * (17 + i * 5), y), 3)

    def _draw_sleeping(self, surface, rect: pygame.Rect) -> None:
        art = effects.BED_ART
        bottom = int(self.floor_y())
        bed_w = rect.width + 6 * art
        left = int(self.x - bed_w / 2)
        effects.draw_bed(surface, left, bottom, bed_w, art, pillow_right=self.facing > 0)

        img = self.portrait()
        img = pygame.transform.rotate(img, -90 * self.facing)
        bob = 1 if math.sin(self.anim * 1.8) > 0 else 0
        r = img.get_rect()
        r.midbottom = (int(self.x), bottom - effects.BED_MATTRESS_H + bob)
        surface.blit(img, r)
        head_x = int(self.x + self.facing * (rect.width / 2 - 14))
        self._draw_zzz(surface, head_x - 12, r.top - 10)

    def _draw_floor_shadow(self, surface, rect: pygame.Rect) -> None:
        fy = int(self.floor_y())
        above = max(0.0, fy - self.y)
        k = 1.0 / (1.0 + above / 320.0)
        width = max(10, int(rect.width * 0.75 * k))
        height = max(4, int(10 * k))
        pygame.draw.ellipse(
            surface, (48, 48, 52),
            (rect.centerx - width // 2, fy - height, width, height),
        )

    def _draw_speed_lines(self, surface, rect: pygame.Rect) -> None:
        speed = math.hypot(self.vx, self.vy)
        if speed < 420:
            return
        if abs(self.vx) < 220:      # почти вертикальный полёт
            for i, side in enumerate((-1, 1)):
                x = rect.centerx + side * (rect.width // 2 + 10 + i * 6)
                top = rect.top - 26 - i * 8
                pygame.draw.line(surface, (40, 40, 48), (x, top), (x, top + 18), 4)
                pygame.draw.line(surface, (235, 235, 240), (x, top), (x, top + 18), 2)
            return
        # Шлейф тянется позади движения: бросок вправо — линии слева.
        back = -1 if self.vx > 0 else 1
        length = min(64, max(18, int(speed * 0.03)))
        for i in range(3):
            y = rect.top + int(rect.height * (0.24 + 0.24 * i))
            x0 = rect.centerx + back * (rect.width // 2 + 7 + i * 7)
            pygame.draw.line(surface, (40, 40, 48), (x0, y + 2), (x0 + back * length, y + 2), 3)
            pygame.draw.line(surface, (235, 235, 240), (x0, y), (x0 + back * length, y), 2)

    def _ghost(self, img: pygame.Surface) -> pygame.Surface:
        key = (id(img), img.get_width(), img.get_height())
        if key not in self._ghost_cache:
            if len(self._ghost_cache) > 8:
                self._ghost_cache.clear()
            ghost = img.copy()
            ghost.fill((90, 90, 90, 255), special_flags=pygame.BLEND_RGB_MULT)
            self._ghost_cache[key] = ghost
        return self._ghost_cache[key]

    def _flipped(self, img: pygame.Surface) -> pygame.Surface:
        key = (id(img), img.get_width(), img.get_height())
        if key not in self._flip_cache:
            if len(self._flip_cache) > 8:
                self._flip_cache.clear()
            self._flip_cache[key] = pygame.transform.flip(img, True, False)
        return self._flip_cache[key]

    def _draw_menu(self, surface: pygame.Surface) -> None:
        rect = self.menu_rect
        pygame.draw.rect(surface, (24, 24, 30), rect, border_radius=8)
        pygame.draw.rect(surface, (220, 220, 230), rect, 2, border_radius=8)
        for row, _action, label, checked in self.menu_rects:
            if row.collidepoint(self.mouse_x, self.mouse_y):
                pygame.draw.rect(surface, (60, 60, 78), row, border_radius=4)
            text = ("✓ " if checked else "  ") + label
            img = self.font_menu.render(text, True, (240, 240, 245))
            surface.blit(img, (row.x + 8, row.y + (row.height - img.get_height()) // 2))
