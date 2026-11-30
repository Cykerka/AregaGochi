"""Кнопки действий: кормить / играть / спать / убрать / достать масло.

Кроссплатформенная деталь: горячие клавиши привязаны к ЦИФРАМ (pygame.K_1..K_5),
а не к буквам — русская и английская раскладки дают разные коды букв,
а цифры одинаковы и на Windows, и на Linux.
"""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.core.actions import Action
from aregagochi.core.pet import Aryug
from aregagochi.ui.panel import make_icon
from aregagochi.ui.text import load_font

BUTTON_BG = (49, 66, 63)
BUTTON_HOVER = (71, 93, 84)
BUTTON_DISABLED = (42, 53, 50)
BUTTON_BORDER = (14, 28, 28)
BUTTON_TEXT = (255, 250, 225)
BUTTER_BG = (255, 208, 85)
BUTTER_HOVER = (255, 227, 129)

# (действие, подпись, цифра)
SPECS = (
    (Action.FEED, "Кормить", "1", "feed"),
    (Action.PLAY, "Дать сцену", "2", "play"),
    (Action.SLEEP, "Спать", "3", "sleep"),
    (Action.CLEAN, "Убрать", "4", "clean"),
    (Action.BUTTER, "Масло", "5", "butter"),
)


class Button:
    """Прямоугольная кнопка: подпись, зона клика, действие."""

    def __init__(self, action: Action, label: str, hotkey: str, icon: str, rect: pygame.Rect) -> None:
        self.action = action
        self.label = label
        self.hotkey = hotkey
        self.key = getattr(pygame, f"K_{hotkey}")
        self.rect = rect
        self.icon = make_icon(icon, 2)
        self.key_font = load_font(14)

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
        hovered = enabled and self.hit(pygame.mouse.get_pos())
        if hovered:
            color = BUTTON_HOVER
        text_color = BUTTON_TEXT
        if enabled and self.action is Action.PLAY:
            color = (82, 139, 119) if hovered else (65, 120, 105)
        elif self.action is Action.BUTTER:
            color = BUTTER_HOVER if hovered else BUTTER_BG
            text_color = BUTTON_BORDER
        if not enabled:
            text_color = (155, 169, 158)
        pygame.draw.rect(surface, BUTTON_BORDER, self.rect.move(0, 3), border_radius=9)
        pygame.draw.rect(surface, color, self.rect, border_radius=9)
        key = self.key_font.render(self.hotkey, True, text_color)
        surface.blit(key, key.get_rect(topright=(self.rect.right - 8, self.rect.top + 6)))
        surface.blit(self.icon, self.icon.get_rect(midtop=(self.rect.centerx, self.rect.top + 7)))
        img = font.render(self.label_for(pet), True, text_color)
        surface.blit(img, img.get_rect(midbottom=(self.rect.centerx, self.rect.bottom - 8)))


class ActionButtons:
    """Ряд из пяти кнопок внизу экрана."""

    HEIGHT = 58
    MARGIN = 9

    def __init__(self) -> None:
        w, h = config.WINDOW_SIZE
        n = len(SPECS)
        bw = (w - self.MARGIN * (n + 1)) // n
        self.buttons = [
            Button(
                action, label, hotkey, icon,
                pygame.Rect(self.MARGIN + i * (bw + self.MARGIN), h - self.HEIGHT - self.MARGIN, bw, self.HEIGHT),
            )
            for i, (action, label, hotkey, icon) in enumerate(SPECS)
        ]

    def handle_event(self, event, pet: Aryug) -> Action | None:
        """Клик мышью или цифра 1–5. Возвращает Action или None."""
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
