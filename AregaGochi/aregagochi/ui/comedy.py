"""Финальная плашка после паузы. Одинаковый ритм в окне и на столе."""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.ui.text import load_font, wrap_text

NUMBERS = (
    ("ОТЗЫВ ИЗ ЗАЛА", "play_ok", "show_review"),
    ("СУД ПО МАСЛЯНЫМ ДЕЛАМ", "play_trial", "show_verdict"),
    ("ПРОГНОЗ ВЫХЛОПА", "play_forecast", "show_weather"),
)

INK = (38, 33, 26)
PAPER = (255, 246, 216)
STAMP = (180, 57, 44)


class Comedy:
    def __init__(self) -> None:
        self.cue: tuple[str, str] | None = None
        self.card: tuple[str, str] | None = None
        self.timer = 0.0
        self.number = 0
        self.title_font = load_font(19)
        self.body_font = load_font(17)

    def clear(self) -> None:
        self.cue = self.card = None
        self.timer = 0.0

    def next_number(self) -> tuple[str, str, str]:
        number = NUMBERS[self.number]
        self.number = (self.number + 1) % len(NUMBERS)
        return number

    def schedule(self, heading: str, text: str) -> None:
        self.clear()
        self.cue = (heading, text)
        self.timer = config.COMEDY_PAUSE_SECONDS

    def update(self, dt: float) -> bool:
        """Возвращает True в кадре, когда финал сменяет реплику."""
        if self.cue is None and self.card is None:
            return False
        self.timer -= dt
        if self.timer > 0:
            return False
        if self.cue is not None:
            self.card, self.cue = self.cue, None
            self.timer += config.COMEDY_CARD_SECONDS
            if self.timer > 0:
                return True
        self.clear()
        return False

    def draw(self, surface: pygame.Surface, top: int, center_x: float | None = None) -> None:
        if self.card is None:
            return
        heading, text = self.card
        width = min(344, surface.get_width() - 24)
        lines = wrap_text(self.body_font, text, width - 32)
        height = 44 + len(lines) * self.body_font.get_linesize()
        if center_x is None:
            center_x = surface.get_width() / 2
        left = max(12, min(round(center_x - width / 2), surface.get_width() - width - 12))
        rect = pygame.Rect(left, top, width, height)
        pygame.draw.rect(surface, INK, rect.move(4, 4), border_radius=4)
        pygame.draw.rect(surface, PAPER, rect, border_radius=4)
        pygame.draw.rect(surface, STAMP, rect, width=2, border_radius=4)
        surface.blit(self.title_font.render(heading, True, STAMP), (rect.x + 16, rect.y + 10))
        pygame.draw.line(surface, STAMP, (rect.x + 16, rect.y + 34), (rect.right - 16, rect.y + 34))
        for i, line in enumerate(lines):
            y = rect.y + 40 + i * self.body_font.get_linesize()
            surface.blit(self.body_font.render(line, True, INK), (rect.x + 16, y))
