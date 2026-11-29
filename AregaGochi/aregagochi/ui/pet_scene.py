"""Общая логика Арыга для любого режима (окно или рабочий стол).

Здесь всё, что не зависит от способа показа: загрузка сейва и спрайта, масштаб,
тик статов, фразы, автосохранение. Конкретный вид — в main_scene.py (окно)
и desktop_scene.py (рабочий стол).
"""

from __future__ import annotations

import math

import pygame

from aregagochi import config
from aregagochi.core import actions, savegame
from aregagochi.core.needs import NeedsEngine
from aregagochi.core.pet import Aryug, Mood
from aregagochi.core.poop import PoopManager
from aregagochi.core.sass import SassEngine
from aregagochi.core.splats import SplatManager
from aregagochi.ui import sprites
from aregagochi.ui.hud import format_age
from aregagochi.ui.scene import Scene
from aregagochi.ui.speech_bubble import SpeechBubble
from aregagochi.ui.text import load_font

OUTLINE = (40, 40, 40)
SHADOW_COLOR = (175, 165, 145)
POOP_FRESH = (125, 85, 45)
POOP_OLD = (90, 62, 38)
ZZZ_COLOR = (80, 80, 140)

# Цвета запасных фигур (когда спрайта нет)
BODY_COLORS = {
    Mood.HAPPY: (110, 190, 90),
    Mood.NEUTRAL: (90, 170, 160),
    Mood.SAD: (110, 130, 170),
    Mood.ANGRY: (210, 90, 80),
    Mood.SLEEPING: (80, 90, 140),
}

MOOD_TINTS = {
    Mood.SAD: (175, 185, 255),
    Mood.ANGRY: (255, 150, 140),
    Mood.SLEEPING: (150, 150, 185),
}


class PetScene(Scene):
    """Арыг + его состояние. Подклассы решают, где и как его рисовать."""

    sprite_height: int = 320   # рост при масштабе 1.0

    def __init__(self, save_dir=None) -> None:
        data = savegame.load_full(save_dir)
        if data is None:
            self.pet, self.poops, self.splats = Aryug(), PoopManager(), SplatManager()
            self.scale = 1.0
            is_new = True
        else:
            self.pet, self.poops, self.splats = data["pet"], data["poops"], data["splats"]
            self.scale = data["scale"]
            is_new = False

        self.save_dir = save_dir
        self.needs = NeedsEngine(self.pet, self.poops, self.splats)
        self.sass = SassEngine(config.PHRASES_FILE)
        self.bubble = SpeechBubble()
        self.font_small = load_font(14)

        self.pixel_k = 1       # во сколько целых раз увеличен нативный спрайт (пиксель-арт без мыла)
        self.sprite_source = self._load_sprite_source()
        self.sprite: pygame.Surface | None = None
        self.tinted: dict[Mood, pygame.Surface] = {}
        self._flip_cache = {}
        self._ghost_cache = {}
        self.set_scale(self.scale)      # подберёт ближайшую целую кратность

        self.anim = 0.0
        self.autosave_timer = 0.0
        if is_new:
            self.say("greeting")

    # --- Спрайт и масштаб ----------------------------------------------------

    def _load_sprite_source(self):
        """Нативный спрайт: 1 пиксель = 1 пиксель арта (маленький). Увеличиваем только в целое число раз."""
        path = sprites.find_image()
        if path is None:
            return None
        return sprites.load_character(path)

    @property
    def native_height(self) -> int:
        return self.sprite_source.get_height() if self.sprite_source is not None else 0

    def _k_range(self) -> tuple[int, int]:
        """Минимальная и максимальная целая кратность, укладывающаяся в PET_SCALE_MIN..MAX."""
        nh = self.native_height
        if nh <= 0:
            return 1, 6
        k_min = max(1, round(config.PET_SCALE_MIN * self.sprite_height / nh))
        k_max = max(k_min, int(config.PET_SCALE_MAX * self.sprite_height / nh))
        return k_min, k_max

    def current_height(self) -> int:
        if self.sprite_source is None:
            return max(24, int(self.sprite_height * max(0.5, self.scale)))
        return max(8, self.native_height * self.pixel_k)

    def _apply_scale(self) -> None:
        self._flip_cache = {}
        self._ghost_cache = {}
        if self.sprite_source is None:
            self.sprite = None
            self.tinted = {}
            return
        k = max(1, self.pixel_k)
        size = (self.sprite_source.get_width() * k, self.sprite_source.get_height() * k)
        # Только nearest: пиксель-арт при сглаживании мылится и даёт тёмный ореол по краям
        self.sprite = pygame.transform.scale(self.sprite_source, size)
        self.tinted = {mood: sprites.tinted(self.sprite, color) for mood, color in MOOD_TINTS.items()}

    def set_pixel_k(self, k: int) -> float:
        """Установить кратность (1 нативный пиксель = k экранных). Возвращает масштаб."""
        k_min, k_max = self._k_range()
        self.pixel_k = max(k_min, min(k_max, int(k)))
        if self.sprite_source is not None:
            self.scale = round(self.native_height * self.pixel_k / self.sprite_height, 2)
        else:
            self.scale = round(max(config.PET_SCALE_MIN, min(config.PET_SCALE_MAX, self.pixel_k * 0.5)), 2)
        self._apply_scale()
        return self.scale

    def set_scale(self, scale: float) -> float:
        """Ближайшая целая кратность к запрошенному масштабу. Возвращает фактический масштаб."""
        scale = max(config.PET_SCALE_MIN, min(config.PET_SCALE_MAX, float(scale)))
        if self.sprite_source is not None:
            k = round(scale * self.sprite_height / self.native_height)
        else:
            k = round(scale * 2)
        return self.set_pixel_k(k)

    def step_scale(self, direction: int) -> float:
        """На одну ступень больше/меньше (колесо мыши, кнопки −/+)."""
        return self.set_pixel_k(self.pixel_k + (1 if direction > 0 else -1))

    # --- Логика -----------------------------------------------------------

    def say(self, event: str, seconds: float | None = None, **fields) -> bool:
        """Фраза по событию. fields подставляются в плейсхолдеры вида {name}. Возвращает, была ли фраза."""
        phrase = self.sass.on_event(event)
        if phrase:
            for key, value in fields.items():
                phrase = phrase.replace("{" + key + "}", str(value))
            self.bubble.show(phrase, seconds=seconds)
            return True
        return False

    def apply_action(self, action: actions.Action) -> None:
        self.say(actions.apply(action, self.pet, self.poops))

    def reset_pet(self) -> None:
        """Новый Арыг: удалить сейв и родить заново."""
        savegame.reset(self.save_dir)
        self.pet, self.poops, self.splats = Aryug(), PoopManager(), SplatManager()
        self.needs = NeedsEngine(self.pet, self.poops, self.splats)
        self.say("greeting")

    def stats_text(self) -> str:
        return (
            f"Сытость {self.pet.hunger:.0f} · Настроение {self.pet.mood:.0f} · "
            f"Энергия {self.pet.energy:.0f}. Мне {format_age(self.pet.age_hours)}."
        )

    def update(self, dt: float) -> None:
        self.anim += dt
        event = self.needs.update(dt)
        if event:
            self._handle_core_event(event)

        quip = self.sass.idle_quip(dt)
        if quip:
            self.bubble.show(quip)

        self.bubble.update(dt)
        self.poops.update(dt)
        self.splats.update(dt)

        self.autosave_timer += dt
        if self.autosave_timer >= config.AUTOSAVE_EVERY_SECONDS:
            self.autosave_timer = 0.0
            self.save()

    def _handle_core_event(self, event: str) -> None:
        """Событие от движка времени: «pooped» кладёт какашку, остальное — фраза."""
        if event == "pooped":
            self._drop_poop()
        else:
            self.say(event)

    def _drop_poop(self) -> None:
        """Арыг сходил: где именно — решает подкласс."""
        self.poops.spawn()
        self.say("pooped")

    def save(self) -> None:
        savegame.save(self.pet, self.poops, self.save_dir, self.splats, self.scale)

    # --- Рисование (общие куски) ------------------------------------------

    def _draw_poop(self, surface: pygame.Surface, x: int, y: int, age: float) -> None:
        """Простая какашка для оконного режима (в рабочем столе — пиксельная из effects)."""
        color = POOP_FRESH if age < 90 else POOP_OLD
        pygame.draw.circle(surface, color, (x, y), 10)
        pygame.draw.circle(surface, color, (x - 10, y + 6), 7)
        pygame.draw.circle(surface, color, (x + 10, y + 6), 7)
        pygame.draw.circle(surface, (255, 255, 255), (x - 3, y - 4), 2)

    def _draw_zzz(self, surface: pygame.Surface, x: int, y: int) -> None:
        zzz = "z" * (1 + int(self.anim * 0.7) % 3)
        img = self.font_small.render(zzz, True, ZZZ_COLOR)
        surface.blit(img, (x, y - int(5 * math.sin(self.anim))))

    def _draw_shapes(self, surface: pygame.Surface, cx: int, feet_y: int, scale: float = 1.0,
                     with_shadow: bool = True) -> tuple[int, int]:
        """Запасной Арыг из фигур (когда спрайта нет). Возвращает точку над головой."""
        state = self.pet.mood_state
        cy = int(feet_y - 62 * scale)
        breath = 1.0 + 0.03 * math.sin(self.anim * 2.5)
        rx, ry = int(72 * scale * breath), int(62 * scale * breath)
        body_rect = (cx - rx, cy - ry, 2 * rx, 2 * ry)
        ear = (int(30 * scale), int(40 * scale))

        if with_shadow:
            pygame.draw.ellipse(surface, SHADOW_COLOR, (cx - rx, cy + ry - int(14 * scale), 2 * rx, int(26 * scale)))
        for ex in (cx - rx + int(10 * scale), cx + rx - int(40 * scale)):
            pygame.draw.ellipse(surface, BODY_COLORS[state], (ex, cy - ry - int(22 * scale), *ear))
        pygame.draw.ellipse(surface, BODY_COLORS[state], body_rect)
        for ex in (cx - rx + int(10 * scale), cx + rx - int(40 * scale)):
            pygame.draw.ellipse(surface, OUTLINE, (ex, cy - ry - int(22 * scale), *ear), 2)
        pygame.draw.ellipse(surface, OUTLINE, body_rect, 2)

        eye_y = cy - int(18 * scale)
        eye_r = max(3, int(13 * scale))
        if state is Mood.SLEEPING:
            for ex in (cx - int(26 * scale), cx + int(26 * scale)):
                pygame.draw.line(surface, OUTLINE, (ex - eye_r, eye_y), (ex + eye_r, eye_y), 3)
            self._draw_zzz(surface, cx + rx - int(15 * scale), cy - ry - int(15 * scale))
        else:
            for ex in (cx - int(26 * scale), cx + int(26 * scale)):
                pygame.draw.circle(surface, (255, 255, 255), (ex, eye_y), eye_r)
                pygame.draw.circle(surface, OUTLINE, (ex, eye_y), eye_r, 2)
                pupil = (200, 40, 40) if state is Mood.ANGRY else OUTLINE
                pygame.draw.circle(surface, pupil, (ex, eye_y + 2), max(2, eye_r // 2))
            if state is Mood.ANGRY:
                pygame.draw.line(surface, OUTLINE, (cx - int(42 * scale), eye_y - int(26 * scale)), (cx - int(14 * scale), eye_y - int(12 * scale)), 4)
                pygame.draw.line(surface, OUTLINE, (cx + int(42 * scale), eye_y - int(26 * scale)), (cx + int(14 * scale), eye_y - int(12 * scale)), 4)

        mouth_y = cy + int(22 * scale)
        half = int(22 * scale)
        if state is Mood.HAPPY:
            pygame.draw.arc(surface, OUTLINE, (cx - half, mouth_y - int(10 * scale), 2 * half, int(26 * scale)), math.pi, 2 * math.pi, 3)
        elif state is Mood.SAD:
            pygame.draw.arc(surface, OUTLINE, (cx - half, mouth_y + int(2 * scale), 2 * half, int(26 * scale)), 0, math.pi, 3)
        elif state is Mood.ANGRY:
            pygame.draw.lines(
                surface, OUTLINE, False,
                [(cx - int(24 * scale), mouth_y), (cx - int(12 * scale), mouth_y + int(6 * scale)), (cx, mouth_y),
                 (cx + int(12 * scale), mouth_y + int(6 * scale)), (cx + int(24 * scale), mouth_y)],
                3,
            )
        elif state is Mood.SLEEPING:
            pygame.draw.line(surface, OUTLINE, (cx - int(8 * scale), mouth_y), (cx + int(8 * scale), mouth_y), 3)
        else:
            pygame.draw.line(surface, OUTLINE, (cx - int(14 * scale), mouth_y), (cx + int(14 * scale), mouth_y), 3)

        return (cx, cy - ry - int(30 * scale))
