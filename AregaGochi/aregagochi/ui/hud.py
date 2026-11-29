"""HUD: полоски статов, возраст и настроение Арыга.

Полоска зелёная, пока всё хорошо, и краснеет по мере скисания —
пусть игроку будет стыдно.
"""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.core.pet import Aryug, Mood
from aregagochi.ui.text import load_font

TEXT_COLOR = (40, 40, 40)
BAR_BG = (70, 70, 70)
BAR_BORDER = (30, 30, 30)

MOOD_LABELS = {
    Mood.HAPPY: "доволен",
    Mood.NEUTRAL: "так себе",
    Mood.SAD: "грустит",
    Mood.ANGRY: "БЕСИТСЯ",
    Mood.SLEEPING: "спит",
}


def bar_color(value: float) -> tuple[int, int, int]:
    """100 → зелёный, 50 → жёлтый, 0 → красный."""
    t = max(0.0, min(1.0, value / 100.0))
    return (int(220 - 160 * t), int(60 + 140 * t), 60)


def format_age(hours: float) -> str:
    """«2ч 15м» — без плавающей точки, 2.2500001ч выглядит глупо."""
    total_minutes = int(hours * 60)
    h, m = divmod(total_minutes, 60)
    return f"{h}ч {m:02d}м"


class StatBar:
    """Одна полоска: подпись слева, заливка по проценту."""

    def __init__(self, label: str, rect) -> None:
        self.label = label
        self.rect = pygame.Rect(rect)
        self.font = load_font(16)

    def draw(self, surface: pygame.Surface, value: float) -> None:
        ratio = max(0.0, min(1.0, value / 100.0))
        pygame.draw.rect(surface, BAR_BG, self.rect, border_radius=4)
        fill_w = int(self.rect.width * ratio)
        if fill_w > 0:
            pygame.draw.rect(
                surface, bar_color(value),
                (self.rect.x, self.rect.y, fill_w, self.rect.height),
                border_radius=4,
            )
        pygame.draw.rect(surface, BAR_BORDER, self.rect, width=1, border_radius=4)

        label_img = self.font.render(self.label, True, TEXT_COLOR)
        label_x = self.rect.x - label_img.get_width() - 8
        surface.blit(label_img, (label_x, self.rect.y - 2))


class Hud:
    """Три полоски + строка «Арыг, возраст — настроение»."""

    ROW_H = 26

    def __init__(self) -> None:
        w, _ = config.WINDOW_SIZE
        self.font = load_font(16)
        self.bars = {
            "hunger": StatBar("Сытость", (118, 10, w - 130, 14)),
            "mood": StatBar("Настроение", (118, 10 + self.ROW_H, w - 130, 14)),
            "energy": StatBar("Энергия", (118, 10 + 2 * self.ROW_H, w - 130, 14)),
        }
        self.info_y = 10 + 3 * self.ROW_H + 2

    def draw(self, surface: pygame.Surface, pet: Aryug) -> None:
        for key, bar in self.bars.items():
            bar.draw(surface, getattr(pet, key))
        info = f"Арыг, {format_age(pet.age_hours)} — {MOOD_LABELS[pet.mood_state]}"
        surface.blit(self.font.render(info, True, TEXT_COLOR), (12, self.info_y))
