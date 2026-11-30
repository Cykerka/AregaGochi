"""Облачко с фразой Арыга.

Матюки должны читаться: непрозрачная бумага, чёрные чернила, перенос по словам.
"""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.ui.text import load_font, wrap_text

PAPER = (255, 252, 240)
INK = (30, 30, 30)
BORDER = (70, 70, 70)


class SpeechBubble:
    """Показывает текст над Арыгом N секунд. Таймер двигается в update(dt)."""

    PAD = 10
    TAIL_H = 14
    MARGIN = 10

    def __init__(self) -> None:
        self.font = load_font(19)
        self.text: str | None = None
        self.lines: list[str] = []
        self.timer = 0.0

    @property
    def visible(self) -> bool:
        return self.text is not None and self.timer > 0

    def show(self, text: str, seconds: float | None = None) -> None:
        self.text = text
        self.lines = []
        self.timer = config.SASS_BUBBLE_SECONDS if seconds is None else seconds

    def hide(self) -> None:
        self.text = None
        self.lines = []
        self.timer = 0.0

    def update(self, dt: float) -> None:
        if self.timer > 0:
            self.timer -= dt
            if self.timer <= 0:
                self.text = None
                self.lines = []

    def draw(
        self, surface: pygame.Surface, anchor: tuple[int, int],
        max_width: int | None = None, top_margin: int = MARGIN,
    ) -> None:
        """anchor — точка, куда указывает хвостик (верх головы Арыга).

        max_width — ограничение ширины облачка (иначе на широком столе фраза растянется на весь экран).
        """
        if not self.visible or not self.text:
            return

        surf_w, _ = surface.get_size()
        if not self.lines:
            limit = surf_w - 2 * self.MARGIN - 2 * self.PAD
            if max_width is not None:
                limit = min(limit, max_width - 2 * self.PAD)
            self.lines = wrap_text(self.font, self.text, limit) or [self.text]

        line_h = self.font.get_linesize()
        text_w = max(self.font.size(line)[0] for line in self.lines)
        bw = text_w + 2 * self.PAD
        bh = line_h * len(self.lines) + 2 * self.PAD

        ax, ay = anchor
        bx = max(self.MARGIN, min(ax - bw // 2, surf_w - bw - self.MARGIN))
        by = max(top_margin, ay - self.TAIL_H - bh)

        pygame.draw.rect(surface, BORDER, (bx + 2, by + 3, bw, bh), border_radius=10)
        pygame.draw.rect(surface, PAPER, (bx, by, bw, bh), border_radius=10)
        pygame.draw.rect(surface, BORDER, (bx, by, bw, bh), width=2, border_radius=10)
        # Хвостик
        tail = [(ax - 10, by + bh - 1), (ax + 10, by + bh - 1), (ax, by + bh + self.TAIL_H)]
        pygame.draw.polygon(surface, PAPER, tail)
        pygame.draw.line(surface, BORDER, tail[0], tail[2], 2)
        pygame.draw.line(surface, BORDER, tail[1], tail[2], 2)

        for i, line in enumerate(self.lines):
            img = self.font.render(line, True, INK)
            surface.blit(img, (bx + self.PAD, by + self.PAD + i * line_h))
