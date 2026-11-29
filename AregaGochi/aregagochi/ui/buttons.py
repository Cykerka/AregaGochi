"""Кнопки действий: кормить / играть / спать / убрать.

Кроссплатформенная деталь: горячие клавиши привязаны к ЦИФРАМ (pygame.K_1..K_4),
а не к буквам — русская и английская раскладки дают разные коды букв,
а цифры одинаковы и на Windows, и на Linux.
"""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.core.actions import Action
from aregagochi.core.pet import Aryug

BUTTON_BG = (70, 130, 180)
BUTTON_HOVER = (90, 160, 210)
BUTTON_DISABLED = (130, 130, 130)
BUTTON_BORDER = (30, 30, 30)
BUTTON_TEXT = (255, 255, 255)

# (действие, подпись, цифра)
SPECS = (
    (Action.FEED, "Кормить", "1"),
    (Action.PLAY, "Играть", "2"),
    (Action.SLEEP, "Спать", "3"),
    (Action.CLEAN, "Убрать", "4"),
)


class Button:
    """Прямоугольная кнопка: подпись, зона клика, действие."""

    def __init__(self, action: Action, label: str, hotkey: str, rect: pygame.Rect) -> None:
        self.action = action
        self.label = label
        self.hotkey = hotkey
        self.key = getattr(pygame, f"K_{hotkey}")
        self.rect = rect

    def is_enabled(self, pet: Aryug) -> bool:
        # Спящего Арыга не кормят и не дёргают
        return not (pet.sleeping and self.action in (Action.FEED, Action.PLAY))

    def label_for(self, pet: Aryug) -> str:
        if self.action is Action.SLEEP and pet.sleeping:
            return "Разбудить"
        return self.label

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface, font, pet: Aryug) -> None:
        enabled = self.is_enabled(pet)
        color = BUTTON_BG if enabled else BUTTON_DISABLED
        if enabled and self.hit(pygame.mouse.get_pos()):
            color = BUTTON_HOVER
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, BUTTON_BORDER, self.rect, width=2, border_radius=8)
        img = font.render(f"{self.label_for(pet)} [{self.hotkey}]", True, BUTTON_TEXT)
        surface.blit(img, img.get_rect(center=self.rect.center))


class ActionButtons:
    """Ряд из четырёх кнопок внизу экрана."""

    HEIGHT = 48
    MARGIN = 8

    def __init__(self) -> None:
        w, h = config.WINDOW_SIZE
        n = len(SPECS)
        bw = (w - self.MARGIN * (n + 1)) // n
        self.buttons = [
            Button(
                action, label, hotkey,
                pygame.Rect(self.MARGIN + i * (bw + self.MARGIN), h - self.HEIGHT - self.MARGIN, bw, self.HEIGHT),
            )
            for i, (action, label, hotkey) in enumerate(SPECS)
        ]

    def handle_event(self, event, pet: Aryug) -> Action | None:
        """Клик мышью или цифра 1–4. Возвращает Action или None."""
        if event.type == pygame.KEYDOWN:
            for b in self.buttons:
                if event.key == b.key and b.is_enabled(pet):
                    return b.action
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.hit(event.pos) and b.is_enabled(pet):
                    return b.action
        return None

    def draw(self, surface: pygame.Surface, font, pet: Aryug) -> None:
        for b in self.buttons:
            b.draw(surface, font, pet)
