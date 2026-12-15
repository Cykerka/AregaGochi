"""Props drawn in mirrored local coordinates, 52 units per actor height."""

import pygame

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
