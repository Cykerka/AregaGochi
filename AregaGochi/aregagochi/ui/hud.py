"""Имя и настроение Арыга в оконном режиме, без полосок потребностей."""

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


class Hud:
    """Минималистичная шапка: имя и настроение, без шкал потребностей."""
    PAPER = (255, 238, 199)

    def __init__(self) -> None:
        self.title = load_font(36).render("Арыг", True, self.PAPER)
        self.font = load_font(18)
        self.moods = {mood: self.font.render(label, True, (166, 195, 181)) for mood, label in MOOD_LABELS.items()}

    def draw(self, surface: pygame.Surface, pet: Aryug) -> None:
        surface.blit(self.title, (20, 22))
        surface.blit(self.moods[pet.mood_state], (21, 56))
