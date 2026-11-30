"""Показатели и настроение Арыга в оконном режиме."""

from __future__ import annotations

import pygame

from aregagochi.core.pet import Aryug, Mood
from aregagochi.ui.text import load_font

MOOD_LABELS = {
    Mood.HAPPY: "доволен",
    Mood.NEUTRAL: "так себе",
    Mood.SAD: "грустит",
    Mood.ANGRY: "БЕСИТСЯ",
    Mood.SLEEPING: "спит",
}


def format_age(hours: float) -> str:
    """«2ч 15м» — без плавающей точки, 2.2500001ч выглядит глупо."""
    total_minutes = int(hours * 60)
    h, m = divmod(total_minutes, 60)
    return f"{h}ч {m:02d}м"


class Hud:
    """Состояние Арыга и три показателя в верхней части окна."""

    STATS = (
        ("hunger", "Сытость", (242, 184, 86)),
        ("mood", "Настроение", (219, 129, 119)),
        ("energy", "Энергия", (137, 191, 171)),
    )
    PAPER = (255, 238, 199)

    def __init__(self) -> None:
        self.title = load_font(36).render("Арыг", True, self.PAPER)
        self.font = load_font(18)
        self.labels = {key: self.font.render(label, True, self.PAPER) for key, label, _ in self.STATS}
        self.moods = {mood: self.font.render(label, True, (166, 195, 181)) for mood, label in MOOD_LABELS.items()}

    def draw(self, surface: pygame.Surface, pet: Aryug) -> None:
        surface.blit(self.title, (20, 22))
        surface.blit(self.moods[pet.mood_state], (21, 56))
        for row, (key, _label, color) in enumerate(self.STATS):
            value = round(getattr(pet, key))
            y = 18 + row * 23
            surface.blit(self.labels[key], (147, y))
            track = pygame.Rect(250, y + 4, 165, 8)
            pygame.draw.rect(surface, (45, 67, 64), track, border_radius=4)
            fill = round(track.width * value / 100)
            if fill:
                pygame.draw.rect(surface, color, (track.x, track.y, fill, track.height), border_radius=4)
            number = self.font.render(f"{value}%", True, self.PAPER)
            surface.blit(number, number.get_rect(topright=(459, y)))
