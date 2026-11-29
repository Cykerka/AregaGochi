"""Обычный оконный режим (запасной): рамка, полоски, кнопки.

Нужен на Linux (там нет прозрачного окна) и при запуске с флагом --window.
"""

from __future__ import annotations

import math
import random

import pygame

from aregagochi.core.pet import Mood
from aregagochi.ui.buttons import ActionButtons
from aregagochi.ui.hud import Hud
from aregagochi.ui.pet_scene import PetScene, SHADOW_COLOR
from aregagochi.ui.text import load_font

BG_COLOR = (236, 240, 230)
FLOOR_COLOR = (205, 195, 165)
FLOOR_LINE = (170, 160, 130)

FLOOR_OFFSET = 40  # насколько ниже линии пола стоят ноги


class MainScene(PetScene):
    """Арыг в окне 480×640: сверху полоски, снизу кнопки."""

    def __init__(self, save_dir=None) -> None:
        super().__init__(save_dir)
        self.hud = Hud()
        self.buttons = ActionButtons()

    def handle_event(self, event) -> None:
        action = self.buttons.handle_event(event, self.pet)
        if action is not None:
            self.apply_action(action)
            return
        # Клик по слюне в окне — вытереть одним движением
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            w, h = pygame.display.get_surface().get_size()
            px, py = event.pos
            for splat in list(self.splats.items):
                if math.hypot(px - splat.x * w, py - splat.y * h) < 60:
                    self.splats.remove(splat)
                    break

    def _handle_core_event(self, event: str) -> None:
        if event == "spit":
            # В окне плюёт в случайное место верхней половины
            self.splats.spawn(y=random.uniform(0.1, 0.45), size=random.uniform(0.8, 1.3) * max(0.5, self.scale))
            self.say("spit")
            return
        super()._handle_core_event(event)

    def draw(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        floor_y = int(h * 0.72)
        surface.fill(BG_COLOR)
        pygame.draw.rect(surface, FLOOR_COLOR, (0, floor_y, w, h - floor_y))
        pygame.draw.line(surface, FLOOR_LINE, (0, floor_y), (w, floor_y), 2)

        for poop in self.poops.items:
            self._draw_poop(surface, int(poop.x * w), int(poop.y * h), poop.age)

        # Слюны — на «стекле» окна
        from aregagochi.ui import effects
        for splat in self.splats.items:
            img = effects.make_splat(splat.seed, splat.size)
            surface.blit(img, img.get_rect(center=(int(splat.x * w), int(splat.y * h))))

        anchor = self._draw_aryug(surface, w, h, floor_y)
        self.bubble.draw(surface, anchor)
        self.hud.draw(surface, self.pet)
        self.buttons.draw(surface, load_font(14), self.pet)

    def _draw_aryug(self, surface: pygame.Surface, w: int, h: int, floor_y: int) -> tuple[int, int]:
        """Рисует Арыга, возвращает точку над головой для облачка."""
        if self.sprite is None:
            return self._draw_shapes(surface, w // 2, int(h * 0.45) + 62)

        state = self.pet.mood_state
        image = self.tinted.get(state, self.sprite)
        bob = 0 if state is Mood.SLEEPING else round(2 * math.sin(self.anim * 2.5))
        feet_y = floor_y + FLOOR_OFFSET
        rect = image.get_rect(midbottom=(w // 2, feet_y + bob))

        shadow_w = int(rect.width * 0.7)
        pygame.draw.ellipse(
            surface, SHADOW_COLOR,
            (rect.centerx - shadow_w // 2, feet_y - 10, shadow_w, 18),
        )
        surface.blit(image, rect)

        if state is Mood.SLEEPING:
            self._draw_zzz(surface, rect.right - 25, rect.top - 12)

        return (rect.centerx, feet_y - image.get_height() - 8)
