"""Props drawn in mirrored local coordinates, 52 units per actor height."""

from functools import lru_cache

import pygame

from aregagochi.ui.text import load_font

from aregagochi.ui.actor import INK, SKIN


class Prop:
    def __init__(self, dst, x, floor, side, size):
        self.dst, self.x, self.y, self.side = dst, x, floor, side
        self.unit = size / 52

    def point(self, x, y):
        return round(self.x + self.side * x * self.unit), round(self.y - y * self.unit)

    def disc(self, x, y, r, color):
        pygame.draw.circle(self.dst, color, self.point(x, y), max(1, round(r * self.unit)))

    def pipe(self, points, width, color):
        path = [self.point(*p) for p in points]
        for w, c in ((width + 2, INK), (width, color)):
            pygame.draw.lines(self.dst, c, False, path, max(1, round(self.unit * w)))

    def panel(self, points, color):
        path = [self.point(*p) for p in points]
        pygame.draw.polygon(self.dst, color, path)
        pygame.draw.lines(self.dst, INK, True, path, max(1, round(self.unit * 1.5)))


def grip(p):
    """Hand on the forward handle in the neutral pose."""
    p.disc(13, 17, 4, INK)
    p.disc(13, 17, 3, SKIN)


def box(p, x, y, w, h, color):
    p.panel([(x, y), (x, y + h), (x + w, y + h), (x + w, y)], color)


@lru_cache(maxsize=96)
def _lettering(text, color, w, h):
    # Store only drawn pixels, never font handles tied to a previous SDL session.
    label = load_font(36).render(text, True, color)
    return pygame.transform.smoothscale(label.subsurface(label.get_bounding_rect()), (w, h))


def lettering(p, text, x, y, width, height, color=INK):
    """Centre the inscription, keeping it readable on both sides of the stage."""
    w, h = max(1, round(width * p.unit)), max(1, round(height * p.unit))
    label = _lettering(text, color, w, h)
    p.dst.blit(label, label.get_rect(center=p.point(x, y)))


def glint(p, x, y, r, color):
    if r * p.unit >= 1:
        star = [(0, 1), (.21, .21), (1, 0), (.21, -.21),
                (0, -1), (-.21, -.21), (-1, 0), (-.21, .21)]
        pygame.draw.polygon(p.dst, color, [p.point(x+i*r, y+j*r) for i, j in star])
