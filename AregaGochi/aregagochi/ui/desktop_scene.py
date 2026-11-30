"""Арыг живёт прямо на рабочем столе: окно на весь экран, но прозрачное.

Что здесь живёт:
  * перетаскивание по всему экрану и честный бросок: скорость считается по последним
    120 мс движения мыши, а отпускание проверяется опросом реальной кнопки каждый кадр
    (если кнопку отпустили над панелью задач, событие до нас не доходит — раньше Арыг
    «зависал» в воздухе);
  * падение: гравитация, кувырок от броска вбок, растяжение, след, линии скорости,
    отскоки с пылью, «БАМ!» с высоты;
  * походка: шаги с лёгким наклоном вперёд и пылью из-под ног, дыхание, оглядывание,
    потягивание, дрожь в ярости, сердечки за поглаживание;
  * сон в пиксельной кровати с бормотанием; масло с анимацией еды (крошки, «ХРУМ!»);
  * взгляд на ярлыки: подходит, тычет пальцем, спрашивает «что за „X“?»;
  * перенос иконок, вытирание слюны, фейковый терминал, танец, обида на спам-клики.
"""

from __future__ import annotations

import math
import random
from enum import IntEnum

import pygame

from aregagochi import config
from aregagochi.core import actions
from aregagochi.core.pet import Mood
from aregagochi.core.mischief import Mischief
from aregagochi.ui import effects
from aregagochi.ui.panel import ControlPanel
from aregagochi.ui.mischief import MischiefStage
from aregagochi.ui.pet_scene import PetScene
from aregagochi.ui.text import load_font

# --- Id пунктов нативного меню ------------------------------------------------------

(MENU_FEED, MENU_PLAY, MENU_SLEEP, MENU_CLEAN, MENU_RESET, MENU_AUTOSTART,
 MENU_EXIT, MENU_WIPE, MENU_BUTTER, MENU_PANEL, MENU_BIGGER, MENU_SMALLER) = range(1, 13)

# --- Состояния -----------------------------------------------------------------------

(STATE_WALK, STATE_PAUSE, STATE_DRAG, STATE_FALL, STATE_BUTTER, STATE_DANCE,
 STATE_SULK, STATE_SLEEP, STATE_STRETCH, STATE_HOP, STATE_RAMPAGE) = range(11)


class Neglect(IntEnum):
    CALM = 0
    CALLING = 1
    ANGRY = 2
    FURIOUS = 3

DRAG_THRESHOLD = 6.0   # px — меньше этого считается «кликнул, а не тащил»

DUST_COLORS = ((210, 210, 210), (170, 170, 170), (130, 130, 130))
CRUMB_COLORS = ((250, 205, 70), (255, 235, 150), (210, 160, 40))
BURST_WORDS = ("БАМ!", "БУМ!", "ШЛЁП!", "ХРЯСЬ!", "БАЦ!")
CRUNCH_WORDS = ("ХРУМ!", "ХРУСТ!", "НЯМ!", "ЧАВК!")

# Виды частиц
P_DUST, P_HEART, P_CRUMB = 0, 1, 2


def _load_mono() -> pygame.font.Font:
    return load_font(14, mono=True)


class DesktopScene(PetScene):
    """Питомец на рабочем столе: гуляет, таскается, летает, спит в кровати, ест масло."""

    sprite_height = config.DESKTOP_PET_HEIGHT

    def __init__(self, exit_cb, menu_cb, save_dir=None, platform_api=None) -> None:
        super().__init__(save_dir)
        self.exit_cb = exit_cb
        self.menu_cb = menu_cb
        self.platform = platform_api
        self.font_mono = _load_mono()
        self.font_hint = load_font(13)
        self.font_burst = load_font(22)
        self.font_small_burst = load_font(16)
        self._heart = effects.make_heart(3)

        # --- Позиция и движение ---
        self.x = 0.0          # центр Арыга, экранные пиксели
        self.y = 0.0          # ноги, экранные пиксели
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.state = STATE_WALK
        self.state_timer = 0.0
        self.target_x = 0.0
        self.running = False
        self.ignored_for = 0.0
        self.neglect_announced = Neglect.CALM
        self.next_hop_at = random.uniform(*config.DESKTOP_HOP_INTERVAL)
        self.hop_elapsed = 0.0
        self.hop_height = 0.0
        self.rampage_stomps = 0
        self.next_rage_quip_at = 0.0
        self.ignore_started = 0.0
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
        self.drag_samples: list[tuple[float, float, float]] = []   # (время, x, y)
        self._mouse_pos = pygame.mouse.get_pos          # можно подменить в тестах
        self._mouse_pressed = pygame.mouse.get_pressed
        self.click_times: list[float] = []
        self.mouse_x = self.mouse_y = 0
        self.wiping = False
        self.wipe_marks: list[tuple[float, float, float]] = []
        self.squash = 0.0
        self.last_drop_height = 0.0
        self.bounces = 0

        # --- Падение ---
        self.spin = 0.0
        self.spin_speed = 0.0
        self.stretch = 0.0
        self.settle = 0.0
        self.trail: list[tuple[float, float, float]] = []
        self.trail_timer = 0.0
        self.particles: list[list] = []
        self.bursts: list[dict] = []

        # --- Живость ---
        self.look_timer = random.uniform(*config.LOOK_AROUND_RANGE)
        self.stretch_timer = random.uniform(*config.STRETCH_INTERVAL)
        self.step_dust_timer = 0.0
        self.mumble_timer = random.uniform(*config.SLEEP_TALK_RANGE)

        # --- Масло / пердёж / терминал ---
        self.butter_timer = random.uniform(*config.BUTTER_EAT_INTERVAL)
        self.big_fart_timer = 0.0
        self.big_fart_origin = (0, 0)
        self.big_fart_seed = 0
        self.hack_until = 0.0
        self.hack_lines: list[str] = []
        self.hack_timer = random.uniform(*config.HACK_SHOW_INTERVAL)
        self.terminal_surface: pygame.Surface | None = None

        # --- Ярлыки: перенос и «что это?» ---
        self.icon_check_timer = config.ICON_CHECK_EVERY
        self.icon_index: int | None = None
        self.icon_carrying = False
        self.icon_carry_until = 0.0
        self.icon_target = None
        self.point_at = (0, 0)
        self.pointing_until = 0.0
        self.icon_cache: list = []
        self.icon_cache_age = 999.0
        self.icon_names: dict[int, str] = {}

        # --- Панель ---
        self.panel = ControlPanel(platform_api)
        self.mischief = Mischief()
        self.mischief_stage = MischiefStage()

        self._place_initial()

    # --- Где Арыг ------------------------------------------------------------

    def _place_initial(self) -> None:
        w, _h = self._screen_size()
        self.x = w * 0.5
        self.y = self.floor_y()
        self._pick_walk_target()

    def floor_y(self) -> float:
        """Y ног Арыга, когда он стоит на полу (верх панели задач)."""
        _, h = self._screen_size()
        return float(h - config.DESKTOP_FLOOR_MARGIN)

    def lying(self) -> bool:
        """Спит в кровати (лежит), а не на руках."""
        return self.pet.sleeping and self.sprite is not None and self.state != STATE_DRAG

    def _pet_rect(self) -> pygame.Rect:
        if self.sprite is None:
            return pygame.Rect(int(self.x) - 40, int(self.y) - 120, 80, 120)
        rect = self.sprite.get_rect()
        if self.lying():
            rect.size = (rect.height, rect.width)   # лежит: рост стал длиной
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

    def _screen_size(self) -> tuple[int, int]:
        return pygame.display.get_surface().get_size()

    # --- Действия (панель и правый клик) ------------------------------------------

    def on_menu(self, cmd: int) -> None:
        by_id = {
            MENU_FEED: "feed", MENU_PLAY: "play", MENU_SLEEP: "sleep", MENU_CLEAN: "clean",
            MENU_RESET: "reset", MENU_AUTOSTART: "autostart", MENU_EXIT: "exit",
            MENU_BIGGER: "bigger", MENU_SMALLER: "smaller", MENU_WIPE: "wipe",
            MENU_BUTTER: "butter", MENU_PANEL: "panel",
        }
        action = by_id.get(cmd)
        if action:
            self._do_panel_action(action)

    def _do_panel_action(self, action: str) -> None:
        if action == "feed":
            self.apply_action(actions.Action.FEED)
        elif action == "play":
            self.apply_action(actions.Action.PLAY)
        elif action == "sleep":
            self.apply_action(actions.Action.SLEEP)
        elif action == "clean":
            self.clean_all()
        elif action == "wipe":
            if self.splats.count:
                self._mark_attention()
            self.clean_splats()
        elif action == "butter":
            self.apply_action(actions.Action.BUTTER)
        elif action == "bigger":
            self.step_scale(1)
        elif action == "smaller":
            self.step_scale(-1)
        elif action == "reset":
            self.reset_pet()
        elif action == "autostart":
            if self.platform is not None:
                self.platform.toggle_autostart()
        elif action == "panel":
            self.panel.toggle()
        elif action == "exit":
            self.exit_cb()

    def apply_action(self, action: actions.Action) -> str | None:
        if action is actions.Action.BUTTER:
            self.start_butter_now()
            return None
        event = super().apply_action(action)
        if event and event != "sleeping":
            self._mark_attention()
        if event == "play_ok" and self.state in (STATE_PAUSE, STATE_WALK):
            self.state = STATE_DANCE
            self.state_timer = config.COMEDY_PAUSE_SECONDS
        return event

    def clean_all(self) -> None:
        self.comedy.clear()
        count = self.poops.count + self.splats.count
        self.poops.clean_all()
        self.clean_splats()
        if count:
            self._mark_attention()
        self.say("cleaned" if count else "nothing_to_clean")

    def clean_splats(self) -> None:
        self.splats.items.clear()
        self.wipe_marks.clear()

    def _panel_should_show(self) -> bool:
        """Панель показываем, когда мышь у нижнего края, над панелью или рядом с Арыгом."""
        if not (config.DEV_MODE and config.SHOW_CONTROLS):
            return False
        mx, my = self.mouse_x, self.mouse_y
        w, h = self._screen_size()
        if my >= h - config.PANEL_BOTTOM_STRIP:
            return True
        if self.panel.rect.collidepoint(mx, my) or self.panel.sub_rect.collidepoint(mx, my):
            return True
        return self._pet_rect().inflate(config.PANEL_NEAR_PET, config.PANEL_NEAR_PET).collidepoint(mx, my)

    # --- События мыши ----------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Возвращает True, если событие съедено (не передавать дальше)."""
        if self.invisible:
            return False
        t = event.type
        # Keep each event's coordinates: queued presses and releases may refer
        # to different positions even if the current pointer is somewhere else.
        if t in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.mouse_x, self.mouse_y = event.pos
        elif self.platform is not None and hasattr(self.platform, "pointer_pos"):
            self.mouse_x, self.mouse_y = self.platform.pointer_pos()

        if self.mischief.kind == "note" and t == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.mischief_stage.note_rect.collidepoint(event.pos):
                self.mischief.finish()
                self.say("note_dismissed")
                return True

        # Панель включается явно для QA, обычный запуск показывает только персонажа.
        if config.DEV_MODE and config.SHOW_CONTROLS and t in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            consumed, action = self.panel.handle_event(event, self._screen_size(), self.floor_y())
            if action:
                self._do_panel_action(action)
                return True
            if consumed:
                return True

        if t == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._on_mouse_down(event.pos)
        if t == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.menu_cb(event.pos)
            return True
        if t == pygame.MOUSEBUTTONDOWN and event.button == 4:
            self.step_scale(1)
            return False
        if t == pygame.MOUSEBUTTONDOWN and event.button == 5:
            self.step_scale(-1)
            return False
        if t == pygame.MOUSEBUTTONUP and event.button == 1:
            return self._on_mouse_up(event.pos)
        if t == pygame.MOUSEMOTION:
            if self.state == STATE_DRAG:
                self._drag_move(event.pos)
                return True
            if self.wiping:
                self._wipe_at(event.pos)
                return True
        return False

    def _on_mouse_down(self, pos: tuple[int, int]) -> bool:
        x, y = pos
        if self._pet_rect().collidepoint(x, y):
            # Считаем только клики ПО Арыгу: раньше сюда попадали и клики мимо
            # (по рабочим столу, при вытирании слюны), и одно поглаживание
            # после пяти таких кликов выдавало «хватит меня кликать».
            now = self.anim
            self.click_times = [c for c in self.click_times if now - c < config.PET_SPAM_WINDOW]
            self.click_times.append(now)
            # ДВОЙНОЙ КЛИК (2 клика в окне спама) — ПОДЗАТЫЛЬНИК: Арыг обижается и мстит
            if len(self.click_times) >= 2:
                self.click_times.clear()
                self._on_slap()
                return True
            self._mark_attention()
            self._begin_drag(x, y)
            return True
        if any(self._splat_rect(s).collidepoint(x, y) for s in self.splats.items):
            self.wiping = True
            self._wipe_at(pos)
            return True
        return False

    def _on_slap(self) -> None:
        """Подзатыльник: обида, вычет настроения и, в половине случаев, плевок в отместку.
        В игноре — не помогает помириться: наоборот, продлевает. Только время лечит."""
        self.pet.mood = max(0.0, self.pet.mood - config.SLAP_MOOD_PENALTY)
        self.say("slap")
        self.squash = 0.12
        if random.random() < config.SLAP_SPIT_CHANCE:
            self._spit()   # отместка: харкнул на стекло
        self.state = STATE_SULK
        self.state_timer = config.MAX_SULK_SECONDS

    def _begin_drag(self, x: int, y: int) -> None:
        """Схватили: прерываем любое занятие (падение, масло, танец) и запоминаем точку хвата."""
        self.mischief.finish()
        self.vanishing = False
        self.state = STATE_DRAG
        self.drag_started = False
        self.drag_moved = False
        self.drag_dx = self.x - x
        self.drag_dy = self.y - y
        self.drag_origin = (float(x), float(y))
        self.drag_samples = [(self.anim, self.x, self.y)]
        self.vx = self.vy = 0.0
        self.spin = self.spin_speed = self.stretch = 0.0
        self.settle = 0.0
        self.bounces = 0
        self.trail.clear()
        self.butter.cancel()
        self.hop_height = 0.0
        self.bubble.hide()

    def _on_mouse_up(self, pos: tuple[int, int]) -> bool:
        if self.wiping:
            self.wiping = False
            return True
        if self.state == STATE_DRAG:
            moved = math.hypot(pos[0] - self.drag_origin[0], pos[1] - self.drag_origin[1]) > DRAG_THRESHOLD
            if moved or self.drag_moved:
                self._release()
            else:
                self._end_drag()
                self._petted()
            return True
        return False

    def _end_drag(self) -> None:
        self.drag_samples = []
        if self.y < self.floor_y():
            self.state = STATE_FALL
            self.last_drop_height = 0.0
        else:
            self.state = STATE_PAUSE
            self.state_timer = 0.6

    def _petted(self) -> None:
        self.pet.mood = min(100.0, self.pet.mood + config.PETTED_MOOD)
        self._spawn_hearts(self._pet_rect().top + 10, config.HEART_COUNT)
        self.comedy.clear()
        self.say("petted")

    def _start_sulk(self) -> None:
        self.hop_height = 0.0
        self.y = self.floor_y()
        self.state = STATE_SULK
        self.state_timer = 6.0
        self.pet.mood = max(0.0, self.pet.mood - 8.0)
        self.say("spam_clicks")

    def _drag_move(self, pos: tuple[int, int]) -> None:
        x, y = pos
        self.x = x + self.drag_dx
        self.y = y + self.drag_dy
        if math.hypot(x - self.drag_origin[0], y - self.drag_origin[1]) > DRAG_THRESHOLD:
            self.drag_moved = True
            if not self.drag_started:
                self.comedy.clear()
                self.say("dragged")
                self.drag_started = True

    # --- Бросок и падение --------------------------------------------------------

    def _throw_velocity(self) -> tuple[float, float]:
        """Скорость мыши за последние THROW_SAMPLE_SECONDS — по ней летит Арыг.

        Фильтр по времени — здесь, а не только в update(): сэмплы могли лежать
        дольше кадра (лаг события), и тогда бросок считал скорость по устаревшей точке.
        """
        if len(self.drag_samples) < 2:
            return 0.0, 0.0
        cut = self.anim - config.THROW_SAMPLE_SECONDS
        fresh = [s for s in self.drag_samples if s[0] >= cut]
        if len(fresh) < 2:
            fresh = self.drag_samples[-2:]
        t0, x0, y0 = fresh[0]
        t1, x1, y1 = fresh[-1]
        dt = t1 - t0
        if dt <= 0:
            return 0.0, 0.0
        vx, vy = (x1 - x0) / dt, (y1 - y0) / dt
        speed = math.hypot(vx, vy)
        if speed > config.MAX_THROW_SPEED:
            k = config.MAX_THROW_SPEED / speed
            vx, vy = vx * k, vy * k
        return vx, vy

    def _release(self) -> None:
        """Отпустили: летит со скоростью руки, кувыркается, падает."""
        self.vx, self.vy = self._throw_velocity()
        self.drag_samples = []
        self.state = STATE_FALL
        height = self.floor_y() - self.y
        self.last_drop_height = height
        self.bounces = 0
        self.spin = 0.0
        self.stretch = 0.0
        self.trail.clear()
        self.trail_timer = 0.0
        self.spin_speed = max(-config.FALL_SPIN_MAX,
                              min(config.FALL_SPIN_MAX, -self.vx * config.FALL_SPIN_PER_VX))
        if height > config.DROP_SAY_HEIGHT:
            self._spawn_dust(self.x, 5, y=self.y - 4)
            self.say("dropped")

    def _land(self) -> None:
        """Касание пола: отскок с пылью или стойка с «плюхом», пылью и руганью."""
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

    # --- Частицы: пыль, сердечки, крошки; вспышки «БАМ!» ----------------------------

    def _particle(self, x: float, y: float, vx: float, vy: float, life: float, color, size: int, kind: int) -> None:
        self.particles.append([x, y, vx, vy, life, color, size, kind, 0.0])

    def _spawn_dust(self, x: float, count: int, y: float | None = None) -> None:
        y = self.floor_y() - 3 if y is None else y
        for _ in range(count):
            self._particle(x + random.uniform(-14, 14), y, random.uniform(-170, 170),
                           random.uniform(-150, -40), random.uniform(0.35, 0.8),
                           random.choice(DUST_COLORS), random.choice((2, 3, 4)), P_DUST)
        self._trim_particles()

    def _spawn_step_dust(self, x: float) -> None:
        """Пылинка из-под ноги при шаге — маленькая и в сторону, противоположную движению."""
        self._particle(x, self.floor_y() - 2, -self.facing * random.uniform(10, 40),
                       random.uniform(-40, -15), random.uniform(0.25, 0.45),
                       random.choice(DUST_COLORS), 2, P_DUST)
        self._trim_particles()

    def _spawn_hearts(self, y: float, count: int) -> None:
        for i in range(count):
            self._particle(self.x + random.uniform(-20, 20), y + random.uniform(-10, 10),
                           0.0, random.uniform(-55, -35), random.uniform(0.9, 1.4),
                           None, 0, P_HEART)
        self._trim_particles()

    def _spawn_crumbs(self, x: float, y: float, count: int) -> None:
        for _ in range(count):
            self._particle(x + random.uniform(-6, 6), y, random.uniform(-90, 90),
                           random.uniform(-120, -40), random.uniform(0.4, 0.8),
                           random.choice(CRUMB_COLORS), random.choice((2, 3)), P_CRUMB)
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
                p[0] += math.sin(p[8] * 7.0) * 14 * dt   # покачивается, всплывая
            else:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[3] += config.PARTICLE_GRAVITY * (0.6 if kind == P_CRUMB else 1.0) * dt
                if p[1] > floor:
                    p[1] = floor
                    p[3] *= -0.3
                    p[2] *= 0.7
            if kind == P_HEART:
                p[1] += p[3] * dt
            if p[4] > 0:
                alive.append(p)
        self.particles = alive
        for burst in self.bursts:
            burst["age"] += dt
        self.bursts = [b for b in self.bursts if b["age"] < b["life"]]

    def _burst(self, word: str | None = None, x: float | None = None, y: float | None = None, small: bool = False) -> None:
        """Комиксовая вспышка у пола — «БАМ!» за сильный удар или «ХРУМ!» при укусе."""
        self.bursts.append({
            "x": int(self.x if x is None else x),
            "y": int(self.floor_y() - self.current_height() * 0.6 if y is None else y),
            "text": word or random.choice(BURST_WORDS),
            "age": 0.0, "life": 0.55 if small else 0.75, "small": small,
        })

    def _draw_particles(self, surface: pygame.Surface) -> None:
        for x, y, _vx, _vy, _life, color, size, kind, _age in self.particles:
            if kind == P_HEART:
                surface.blit(self._heart, self._heart.get_rect(center=(int(x), int(y))))
            else:
                pygame.draw.rect(surface, color, (int(x), int(y), size, size))

    def _draw_bursts(self, surface: pygame.Surface) -> None:
        for b in self.bursts:
            t = b["age"] / b["life"]
            pop = min(1.0, b["age"] * 12) * (1.0 - max(0.0, t - 0.6) / 0.4)
            r = int((20 if b.get("small") else 38) * pop)
            if r < 3:
                continue
            pts = []
            for i in range(16):
                ang = i * math.pi / 8
                rad = r if i % 2 == 0 else r * 0.55
                pts.append((b["x"] + math.cos(ang) * rad * 1.3, b["y"] + math.sin(ang) * rad * 0.8))
            pygame.draw.polygon(surface, (255, 222, 80), pts)
            pygame.draw.polygon(surface, (60, 40, 20), pts, 3 if not b.get("small") else 2)
            font = self.font_small_burst if b.get("small") else self.font_burst
            img = font.render(b["text"], True, (60, 40, 20))
            surface.blit(img, img.get_rect(center=(b["x"], b["y"])))

    # --- Слюна: вытирание ------------------------------------------------------

    def _splat_rect(self, splat) -> pygame.Rect:
        w, h = self._screen_size()
        sw = int(30 * config.SPIT_PIXEL_SCALE * splat.size)
        sh = int(24 * config.SPIT_PIXEL_SCALE * splat.size)
        return pygame.Rect(int(splat.x * w - sw / 2), int(splat.y * h - sh / 2), sw, sh)

    def _wipe_at(self, pos: tuple[int, int]) -> None:
        self.wipe_marks.append((float(pos[0]), float(pos[1]), self.anim))
        for splat in list(self.splats.items):
            rect = self._splat_rect(splat)
            cx, cy = rect.center
            reach = config.WIPE_RADIUS + max(rect.w, rect.h) * 0.5 * math.sqrt(max(splat.leftover, 0.05))
            if math.hypot(pos[0] - cx, pos[1] - cy) < reach:
                splat.leftover -= 0.12
                if splat.leftover <= config.WIPE_LEFTOVER:
                    self.splats.remove(splat)
                    self._mark_attention()
                    self.say_ambient("wiped")
        if len(self.wipe_marks) > 60:
            self.wipe_marks = self.wipe_marks[-60:]

    def _drop_poop(self) -> None:
        """Арыг сходил под себя. Размер какашки = размер Арыга в этот момент."""
        w, h = self._screen_size()
        self.poops.spawn(x=self.x / w, y=self.floor_y() / h, size=self.scale)
        self.say_ambient("pooped")

    def _handle_core_event(self, event: str) -> None:
        if event == "pooped":
            self._drop_poop()
        elif event == "spit":
            self._spit()
        else:
            super()._handle_core_event(event)

    def _spit(self) -> None:
        """Харкается вперёд по взгляду. Большой Арыг харкает большой слюной."""
        w, h = self._screen_size()
        head_x = self.x / w
        head_y = (self._head_top() + int(self.current_height() * 0.35)) / h
        tx = head_x + self.facing * random.uniform(0.05, 0.22)
        ty = head_y - random.uniform(-0.05, 0.18)
        size = random.uniform(0.8, 1.3) * max(0.5, self.scale)
        self.splats.spawn(x=min(0.95, max(0.05, tx)), y=min(0.88, max(0.08, ty)), size=size)
        self.say_ambient("spit")
        self.squash = 0.08

    # --- Походка, взгляд, потягивание -----------------------------------------------

    def _icons(self) -> list:
        if self.icon_cache_age > config.ICON_CACHE_SECONDS:
            from aregagochi.platform import desktop_icons
            self.icon_cache = desktop_icons.list_icons()
            self.icon_cache_age = 0.0
        return self.icon_cache

    def _walk_range(self) -> tuple[float, float]:
        w, _h = self._screen_size()
        half = max(30, self._pet_rect().width // 2)
        lo, hi = half + 10, w - half - 10
        if lo >= hi:
            return w / 2, w / 2
        return lo, hi

    def _pick_walk_target(self) -> None:
        lo, hi = self._walk_range()
        self.running = False
        icons = [i for i in self._icons() if lo <= i.x <= hi]
        if icons and random.random() < config.ICON_TALK_CHANCE:
            icon = random.choice(icons)
            self.icon_target = icon
            self.target_x = float(icon.x)
            return
        self.icon_target = None
        self.target_x = random.uniform(lo, hi) if hi > lo else lo
        self.running = abs(self.target_x - self.x) > self.current_height() * 0.5 and random.random() < config.RUN_CHANCE

    def _walk_step(self, dt: float) -> None:
        speed = config.WALK_SPEED_ANGRY if self.pet.mood_state is Mood.ANGRY else config.WALK_SPEED
        if self.running:
            speed = config.RUN_SPEED
        dx = self.target_x - self.x
        if abs(dx) <= speed * dt:
            self.x = self.target_x
            self.state = STATE_PAUSE
            self.state_timer = random.uniform(*config.WALK_PAUSE_RANGE)
            if self.icon_target is not None:
                self._point_at_icon()
            return
        self.facing = 1 if dx > 0 else -1
        self.x += (speed if dx > 0 else -speed) * dt
        self.step_dust_timer -= dt
        if self.step_dust_timer <= 0:
            self.step_dust_timer = config.WALK_STEP_DUST_EVERY
            self._spawn_step_dust(self.x - self.facing * 8)

    @property
    def neglect(self) -> Neglect:
        return Neglect(sum(self.ignored_for >= threshold for threshold in config.NEGLECT_THRESHOLDS))

    def _mark_attention(self) -> None:
        self.ignored_for = 0.0
        self.neglect_announced = Neglect.CALM
        # Хозяин проявился: если Арыг был в игноре — помириться можно только
        # погладив/покормив (то есть этим вызовом). Обидчик-подзатыльник так же
        # сбрасывает счётчик: бить — тоже внимание, пусть и плохое.
        if self.pet.ignoring:
            self.pet.ignoring = False
            self.say("ignore_apology")
        self.pet.touch()

    # --- Игнор («ты меня бросил») и требование еды -----------------------------

    def _update_ignoring(self, dt: float) -> None:
        """Долго не было хозяина — Арыг ВКЛЮЧАЕТ игнор: не реагирует на клики,
        злит и произносит обиженные реплики. Лечится только временем + миром."""
        if self.pet.ignoring:
            return   # уже включён; выключит _mark_attention после мирного жеста
        if (self.ignored_for >= config.IGNORE_AFTER_HOURS * 3600.0
                and not self.pet.sleeping and self.state != STATE_DRAG):
            self.pet.ignoring = True
            self.ignore_started = self.anim
            self.say("ignore_mode", seconds=config.SASS_BUBBLE_SECONDS * 1.5)

    def reset_pet(self) -> None:
        super().reset_pet()
        self._mark_attention()
        if self.state not in (STATE_DRAG, STATE_FALL):
            self.state = STATE_PAUSE
            self.state_timer = 0.5
            self.hop_height = 0.0
            self.y = self.floor_y()

    def _react_to_neglect(self) -> None:
        level = self.neglect
        if level <= self.neglect_announced or self.comedy.cue:
            return

        self.neglect_announced = level
        if level is Neglect.CALLING:
            self.say("neglect_call")
            return

        if self.state != STATE_RAMPAGE:
            self.icon_target = None
            self.pointing_until = 0.0
            self.rampage_stomps = 0
            if self.icon_carrying:
                self._drop_icon()
            self.state = STATE_RAMPAGE
        self.next_hop_at = self.anim
        self._rage_quip(level)

    def _rage_quip(self, level: Neglect) -> None:
        self.comedy.clear()
        self.say("neglect_furious" if level is Neglect.FURIOUS else "neglect_angry")
        self.next_rage_quip_at = self.anim + config.RAMPAGE_QUIP_INTERVAL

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
                self._burst("БА-БАМ!" if level is Neglect.FURIOUS else "ТОП!", y=self.floor_y() - 36)
                if level is Neglect.FURIOUS and self.rampage_stomps % 2 == 0:
                    if self.splats.count < config.SPIT_MAX_ON_SCREEN:
                        self._spit()
                    if self.poops.count < config.POOP_MAX_ON_SCREEN:
                        self._drop_poop()
        else:
            self.step_dust_timer -= dt
            if self.step_dust_timer <= 0:
                self.step_dust_timer = config.WALK_STEP_DUST_EVERY / 2
                self._spawn_step_dust(self.x - self.facing * 8)

    def _look_around(self, dt: float) -> None:
        if self.anim < self.pointing_until:
            return
        self.look_timer -= dt
        if self.look_timer <= 0:
            self.look_timer = random.uniform(*config.LOOK_AROUND_RANGE)
            if random.random() < 0.6:
                self.facing *= -1

    def _point_at_icon(self) -> None:
        """Подошёл к ярлыку: поворачивается, тычет пальцем и спрашивает, что это."""
        icon = self.icon_target
        if icon is None:
            return
        self.point_at = (icon.x, icon.y)
        self.pointing_until = self.anim + config.POINT_SECONDS
        self.facing = 1 if icon.x >= self.x else -1
        if not (self.comedy.cue or self.comedy.card):
            self.say("icon_question", name=self._icon_name(icon.index), seconds=config.POINT_SECONDS)
        self.icon_target = None

    def _icon_name(self, index: int) -> str:
        if index not in self.icon_names:
            from aregagochi.platform import desktop_icons
            self.icon_names[index] = desktop_icons.get_icon_name(index) or "вот эта хрень"
        return self.icon_names[index]

    # --- Масло и большой пук ----------------------------------------------------

    def start_butter_now(self) -> None:
        """По кнопке: сразу садится есть масло (если его не тащат и он не летит)."""
        if self.state in (STATE_BUTTER, STATE_DRAG, STATE_FALL) or self.big_fart_timer > 0:
            return
        self._mark_attention()
        self._start_butter()

    def _start_butter(self) -> None:
        self.butter_timer = random.uniform(*config.BUTTER_EAT_INTERVAL)
        self.state = STATE_BUTTER
        self.hop_height = 0.0
        self.y = self.floor_y()
        self.start_butter()

    def _butter_pos(self) -> tuple[float, float]:
        """Где держит масло (перед грудью, чуть в сторону взгляда)."""
        return self.x - self.facing * 6, self.y - self.current_height() * 0.42

    def _butter_step(self, dt: float) -> None:
        if not self.butter_step(dt):
            return
        self.squash = 0.12
        bx, by = self._butter_pos()
        self._spawn_crumbs(bx, by, 6)
        self._burst(random.choice(CRUNCH_WORDS), x=bx, y=by - 24, small=True)
        if not self.butter_bites:
            self._spawn_hearts(self._head_top(), 3)
            self._big_fart()

    def _big_fart(self) -> None:
        self.big_fart_timer = config.BIG_FART_SECONDS
        self.big_fart_seed = random.randrange(1 << 30)
        self.big_fart_origin = (int(self.x), int(self.y - 10))
        self.state = STATE_PAUSE
        self.state_timer = config.BIG_FART_SECONDS + 0.5
        self.butter_finale()

    # --- Фейковый терминал -------------------------------------------------------

    HACK_SCRIPTS = (
        ("АРЫГ ОС / ЦЕНТР ОБНОВЛЕНИЙ", "Обновление «Масло 82,5%»", "Проверка подписи: обёртка помята", "Результат: обновление съедено"),
        ("АНТИВИРУС / ОТЧЁТ", "Обнаружен подозрительный выхлоп", "Карантин: открыт форточкой", "Виновник: ушёл за добавкой"),
        ("ЯДРО / ПАНИКА", "Причина: слишком много хлеба", "Решение: убрать хлеб", "Отчёт подписал: Арыг"),
        ("ХРАНИЛИЩЕ / ПРОВЕРКА", "Свободное место: 0%", "Корзина: пуста", "Холодильник: тоже, кстати"),
    )

    def _show_hack(self) -> None:
        self.hack_timer = random.uniform(*config.HACK_SHOW_INTERVAL)
        self.hack_lines = list(random.choice(self.HACK_SCRIPTS))
        self.hack_until = self.anim + config.HACK_SHOW_SECONDS
        self.terminal_surface = None
        self.say_ambient("hack")

    # --- Файлы на рабочем столе --------------------------------------------------

    def _icon_step(self, dt: float) -> None:
        # Не перемещать настоящие ярлыки: шалости остаются внутри приложения.
        if not config.DEV_MODE:
            return
        from aregagochi.platform import desktop_icons

        if self.icon_carrying:
            self.icon_carry_until -= dt
            if self.icon_index is not None:
                desktop_icons.move_icon(self.icon_index, int(self.x - self.facing * 40), int(self.y - 90))
            if self.icon_carry_until <= 0 or self.state not in (STATE_WALK, STATE_PAUSE):
                self._drop_icon()
            return

        self.icon_check_timer -= dt
        if self.icon_check_timer > 0 or self.state not in (STATE_WALK, STATE_PAUSE):
            return
        self.icon_check_timer = config.ICON_CHECK_EVERY
        if random.random() > config.ICON_GRAB_CHANCE:
            return
        icons = self._icons()
        if not icons:
            return
        best, best_d = None, config.ICON_GRAB_RANGE
        for icon in icons:
            d = math.hypot(icon.x - self.x, (icon.y + 20) - (self.y - 40))
            if d < best_d:
                best, best_d = icon, d
        if best is not None:
            self.icon_index = best.index
            self.icon_carrying = True
            self.icon_carry_until = random.uniform(*config.ICON_CARRY_RANGE)
            self.say_ambient("carry_icon")

    def _drop_icon(self) -> None:
        self.icon_carrying = False
        self.icon_index = None
        self.say_ambient("drop_icon")

    # --- Главный тик -----------------------------------------------------------

    def update(self, dt: float) -> None:
        elapsed = max(0.0, dt)
        if not self.pet.sleeping and self.state != STATE_DRAG:
            self.ignored_for += dt
        super().update(dt)          # статы, фразы, автосейв, какашки/слюны по таймерам
        dt = min(dt, 0.05)
        self._update_ignoring(dt)
        self.squash = max(0.0, self.squash - dt)
        self.big_fart_timer = max(0.0, self.big_fart_timer - dt)
        if self.hack_until and self.anim >= self.hack_until:
            self.hack_until = 0.0
            self.terminal_surface = None
        if config.DEV_MODE and config.SHOW_CONTROLS:
            self.panel.update(dt, self._panel_should_show())
        self._update_particles(dt)
        if self._update_disappearing(elapsed):
            return
        available = (
            not self.pet.sleeping and not self.vanishing
            and self.state not in (STATE_DRAG, STATE_FALL, STATE_BUTTER)
            and not self.comedy.cue and not self.comedy.card and not self.big_fart_timer
        )
        started = self.mischief.update(dt, available)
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
        self.icon_cache_age += dt
        if self.settle > 0:
            self.settle -= dt
            self.spin *= math.exp(-14.0 * dt)
            if self.settle <= 0:
                self.spin = 0.0

        # Сон: в кровати, с бормотанием (тащить спящего можно — тогда он «на руках»)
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
            # Следуем за реальной мышью каждый кадр (события могут теряться над панелью задач),
            # и проверяем реальную кнопку: отпустили — значит бросили, даже без события.
            pos = self._mouse_pos()
            if pos != (int(self.x - self.drag_dx), int(self.y - self.drag_dy)):
                self._drag_move(pos)
            if not self._mouse_pressed()[0]:
                self._release()
                return
            self.drag_samples.append((self.anim, self.x, self.y))
            cut = self.anim - config.THROW_SAMPLE_SECONDS
            fresh = [s for s in self.drag_samples if s[0] >= cut]
            self.drag_samples = fresh or self.drag_samples[-1:]
            return

        if self.state == STATE_FALL:
            self.vy += config.GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.spin += self.spin_speed * dt
            self.stretch = min(config.FALL_STRETCH_MAX, abs(self.vy) / 3200.0)
            self.trail_timer -= dt
            if self.trail_timer <= 0 and abs(self.vy) > 300:
                self.trail_timer = config.FALL_TRAIL_EVERY
                self.trail.append((self.x, self.y, self.spin))
                self.trail = self.trail[-4:]
            w, _h = self._screen_size()
            half = max(20, self._pet_rect().width // 2)
            if self.x < half:
                self.x = half
                self.vx = abs(self.vx) * 0.5
            elif self.x > w - half:
                self.x = w - half
                self.vx = -abs(self.vx) * 0.5
            if self.y >= self.floor_y():
                self._land()
            return

        if self.state in (STATE_WALK, STATE_PAUSE, STATE_DANCE, STATE_STRETCH, STATE_RAMPAGE):
            self._react_to_neglect()

        if self.state == STATE_RAMPAGE:
            self._rampage_step(dt)
            return

        if self.state == STATE_HOP:
            self._dash_step(dt, config.RUN_SPEED if self.running else config.WALK_SPEED)
            if self._advance_hop(dt):
                self.state = STATE_PAUSE
                self.state_timer = 0.4
            return

        if (self.state in (STATE_WALK, STATE_PAUSE) and self.anim >= self.next_hop_at
                and self.icon_target is None and self.anim >= self.pointing_until
                and not self.big_fart_timer and not self.comedy.cue):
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
        elif self.state == STATE_BUTTER:
            self._butter_step(dt)
            return

        # Потягивается, когда давно не тялся
        self.stretch_timer -= dt
        if self.stretch_timer <= 0:
            self.stretch_timer = random.uniform(*config.STRETCH_INTERVAL)
            if self.state in (STATE_PAUSE, STATE_WALK) and self.anim >= self.pointing_until:
                self.state = STATE_STRETCH
                self.state_timer = config.STRETCH_SECONDS
                self.say_ambient("stretch")

        # Танец: когда в системе играет музыка (проверяем изредка и не задаром),
        # или когда очень доволен — просто так.
        if self.state in (STATE_WALK, STATE_PAUSE):
            self.music_check_timer -= dt
            if (self.platform is not None and self.music_check_timer <= 0.0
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
            if (self.pet.mood > 90
                    and random.random() < config.DANCE_CHANCE_PER_SECOND * dt):
                self.state = STATE_DANCE
                self.state_timer = 3.0
                self.say_ambient("dance")

        # Масло само
        self.butter_timer -= dt
        if self.butter_timer <= 0 and self.state in (STATE_WALK, STATE_PAUSE) and not self.big_fart_timer and not self.comedy.cue:
            self._start_butter()

        # Фейковый терминал
        if not self.hack_until:
            self.hack_timer -= dt
            if self.hack_timer <= 0 and self.state in (STATE_WALK, STATE_PAUSE):
                self._show_hack()

        # Файлы на рабочем столе
        self._icon_step(dt)

    # --- Рисование ---------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))          # чистый чёрный = прозрачный (цветовой ключ окна)
        if self.invisible:
            return
        w, h = surface.get_size()

        self._draw_poops(surface, w, h)
        self._draw_splats(surface, w, h)
        self._draw_particles(surface)
        self._draw_bursts(surface)
        if not self.mischief_stage.draw_pet(surface, self):
            self._draw_pet(surface)
        self._draw_butter(surface)

        if self.big_fart_timer > 0:
            progress = 1.0 - self.big_fart_timer / config.BIG_FART_SECONDS
            effects.draw_fart_cloud(surface, self.big_fart_origin, progress, self.big_fart_seed)

        if self.hack_until > 0:
            self._draw_terminal(surface, w, h)

        if config.DEV_MODE and config.SHOW_CONTROLS:
            self.panel.draw(surface, self.pet, self.scale, (w, h), self.floor_y())
        anchor = self._bubble_anchor()
        self.comedy.draw(surface, top=max(12, anchor[1] - 105), center_x=anchor[0])
        self.bubble.draw(surface, anchor, max_width=min(360, w - 20))
        self.mischief_stage.draw_props(surface, self)

    def _update_disappearing(self, dt: float) -> bool:
        """Short random hide-and-seek gag; never grabs input while invisible."""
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
                self.say_ambient("first_appearance")
            else:
                self._burst("ТА-ДА!", y=self.floor_y() - 46)
                self.say_ambient("reappear")
            return False

        if self.vanishing:
            if ((config.DEV_MODE and self.panel.pinned) or self.pet.sleeping
                    or self.state in (STATE_DRAG, STATE_FALL, STATE_BUTTER)):
                self.vanishing = False
                self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
                return False
            self.vanish_remaining -= dt
            if self.vanish_remaining <= 0:
                self.vanishing = False
                self.invisible = True
                self.vanish_remaining = random.uniform(*config.VANISH_DURATION)
                self.bubble.hide()
                self.comedy.clear()
                return True
            return False

        self.vanish_timer -= dt
        can_vanish = (
            self.vanish_timer <= 0
            and (not config.DEV_MODE or not self.panel.pinned)
            and not self.pet.sleeping
            and self.state not in (STATE_DRAG, STATE_FALL, STATE_BUTTER)
            and not self.big_fart_timer
            and not self.comedy.cue
            and not self.comedy.card
        )
        if not can_vanish:
            return False
        self.vanishing = True
        self.vanish_remaining = config.VANISH_WARNING_SECONDS
        self.vanish_timer = random.uniform(*config.VANISH_INTERVAL)
        self.say_ambient("disappear")
        return False

    def _draw_pet(self, surface: pygame.Surface) -> None:
        rect = self._pet_rect()
        if self.lying():
            self._draw_sleeping(surface, rect)
            return
        state = self.pet.mood_state
        bob = 0
        angle = self.spin
        if self.state in (STATE_WALK, STATE_RAMPAGE):
            fast = self.running or self.state == STATE_RAMPAGE
            bob = 0 if self.hop_height else int(config.WALK_HOP_PX * abs(math.sin(self.anim * config.WALK_HOP_RATE * (1.7 if fast else 1))))
            angle -= self.facing * config.WALK_LEAN_DEG * (3 if fast else 1)
        elif self.state == STATE_HOP:
            angle -= self.facing * 8 * math.sin(self.hop_elapsed / config.DESKTOP_HOP_SECONDS * math.pi)
        elif self.state == STATE_DANCE:
            bob = int(8 * abs(math.sin(self.anim * 9)))
            angle += 6 * math.sin(self.anim * 9)
        elif self.state == STATE_BUTTER:
            bob = 8   # присел
        elif self.state == STATE_SULK:
            bob = 4
            angle -= 4
        else:
            bob = 1 if math.sin(self.anim * config.BREATH_RATE) > 0 else 0   # дышит
        if state is Mood.ANGRY and self.state in (STATE_PAUSE, STATE_WALK):
            bob += random.randint(0, config.ANGRY_JITTER_PX)                   # злится — дрожит

        raging = self.state == STATE_RAMPAGE and self.neglect >= Neglect.ANGRY
        img = self.portrait(startled=self.big_fart_timer > config.BIG_FART_SECONDS - 0.6)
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
            if self.state == STATE_STRETCH:   # потягивается: вверх и чуть уже
                img = pygame.transform.smoothscale(img, (int(img.get_width() * 0.94), int(img.get_height() * 1.08)))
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

        if self.anim < self.pointing_until:
            self._draw_pointing(surface, rect)
        if self.pet.sleeping:
            self._draw_zzz(surface, rect.right - 10, rect.top)

    def _draw_rage_motion(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        """Короткие комиксовые штрихи идут за Арыгом, а не по всему экрану."""
        color = (255, 173, 99) if self.neglect is Neglect.FURIOUS else (224, 113, 86)
        edge = rect.left - 9 if self.facing > 0 else rect.right + 9
        for i, fraction in enumerate((0.28, 0.46, 0.66)):
            x = edge - self.facing * int((self.anim * 110 + i * 15) % 32)
            y = rect.top + int(rect.height * fraction)
            pygame.draw.line(surface, color, (x, y), (x - self.facing * (17 + i * 5), y), 3)

    def _draw_sleeping(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        """Кровать сбоку, Арыг лежит на ней (спрайт повёрнут), дышит, видит сны."""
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

    def _draw_pointing(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        """Тычет пальцем в ярлык: рука-палка у плеча и бегущий пунктир до иконки."""
        tx, ty = self.point_at
        hx = rect.centerx + self.facing * (rect.width // 2 + 4)
        hy = rect.top + rect.height // 3
        dx, dy = tx - hx, ty - hy
        dist = math.hypot(dx, dy)
        if dist < 1:
            return
        ux, uy = dx / dist, dy / dist
        hand = effects.make_hand(4)
        hand = pygame.transform.rotate(hand, -math.degrees(math.atan2(dx, -dy)))
        surface.blit(hand, hand.get_rect(center=(int(hx + ux * 26), int(hy + uy * 26))))
        start, end = 46, max(46, dist - 44)
        d = start + (self.anim * 36) % 18
        while d < end:
            px, py = hx + ux * d, hy + uy * d
            pygame.draw.rect(surface, (40, 40, 48), (int(px) - 3, int(py) - 3, 6, 6))
            pygame.draw.rect(surface, (255, 230, 120), (int(px) - 2, int(py) - 2, 4, 4))
            d += 18

    def _draw_floor_shadow(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        fy = int(self.floor_y())
        above = max(0.0, fy - self.y)
        k = 1.0 / (1.0 + above / 320.0)
        width = max(10, int(rect.width * 0.75 * k))
        height = max(4, int(10 * k))
        pygame.draw.ellipse(surface, (48, 48, 52), (rect.centerx - width // 2, fy - height, width, height))

    def _draw_speed_lines(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        if abs(self.vy) < 350:
            return
        for i, side in enumerate((-1, 1)):
            x = rect.centerx + side * (rect.width // 2 + 10 + i * 6)
            top = rect.top - 26 - i * 8
            pygame.draw.line(surface, (40, 40, 48), (x, top), (x, top + 18), 4)
            pygame.draw.line(surface, (235, 235, 240), (x, top), (x, top + 18), 2)

    def _ghost(self, img: pygame.Surface) -> pygame.Surface:
        cache = getattr(self, "_ghost_cache", None)
        if cache is None:
            cache = self._ghost_cache = {}
        key = (id(img), img.get_width(), img.get_height())
        if key not in cache:
            if len(cache) > 8:
                cache.clear()
            ghost = img.copy()
            ghost.fill((90, 90, 90, 255), special_flags=pygame.BLEND_RGB_MULT)
            cache[key] = ghost
        return cache[key]

    def _flipped(self, img: pygame.Surface) -> pygame.Surface:
        cache = getattr(self, "_flip_cache", None)
        if cache is None:
            cache = self._flip_cache = {}
        key = (id(img), img.get_width(), img.get_height())
        if key not in cache:
            if len(cache) > 8:
                cache.clear()
            cache[key] = pygame.transform.flip(img, True, False)
        return cache[key]

    def _draw_butter(self, surface: pygame.Surface) -> None:
        if self.state != STATE_BUTTER or not self.butter.has_unwrapped:
            return
        img = effects.make_butter(self.butter_bites, config.BUTTER_BITES)
        bx, by = self._butter_pos()
        r = img.get_rect()
        r.center = (int(bx), int(by))
        surface.blit(img, r)

    def _draw_poops(self, surface: pygame.Surface, w: int, h: int) -> None:
        for poop in self.poops.items:
            scale = max(2, int(round(config.POOP_PIXEL_SCALE * max(0.5, poop.size))))
            img = effects.make_poop("fresh" if poop.age < 120 else "old", scale)
            cx, cy = int(poop.x * w), int(poop.y * h)
            r = img.get_rect(midbottom=(cx, cy + 6))
            surface.blit(img, r)
            effects.draw_stink(surface, cx, r.top - 4, self.anim + poop.x * 10, scale)
            effects.draw_flies(surface, cx, r.top - 10, self.anim + poop.y * 7, r.width // 2 + 6)

    def _draw_splats(self, surface: pygame.Surface, w: int, h: int) -> None:
        for splat in self.splats.items:
            img = effects.make_splat(splat.seed, splat.size * max(0.5, splat.leftover ** 0.5))
            r = img.get_rect(center=(int(splat.x * w), int(splat.y * h)))
            surface.blit(img, r)
        for mx, my, born in list(self.wipe_marks):
            if self.anim - born > 0.4:
                self.wipe_marks.remove((mx, my, born))
                continue
            pygame.draw.line(surface, (200, 205, 210), (int(mx - 20), int(my - 8)), (int(mx + 20), int(my + 8)), 3)

    def _draw_terminal(self, surface: pygame.Surface, w: int, h: int) -> None:
        if self.terminal_surface is None:
            self.terminal_surface = effects.make_terminal(self.hack_lines, self.font_mono)
        r = self.terminal_surface.get_rect(topright=(w - 40, 40))
        surface.blit(self.terminal_surface, r)
