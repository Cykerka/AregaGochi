"""Пиксель-арт, нарисованный кодом: кровать, сердечки, сетка спрайтов.

Всё рисуется на маленькой сетке (1 «пиксель» = scale экранных пикселей) и
масштабируется без сглаживания — получается честный пиксель-арт.
"""

from __future__ import annotations

import pygame

# --- Кровать ---------------------------------------------------------------

BED_ART = 6                       # «пиксель» кровати, экранных px
BED_MATTRESS_H = 4 * BED_ART      # на какой высоте над полом лежит Арыг
BED_FRAME = (150, 100, 50)
BED_FRAME_DARK = (110, 70, 34)
BED_MATTRESS = (236, 232, 222)
BED_MATTRESS_DARK = (200, 196, 186)
BED_PILLOW = (250, 250, 255)
BED_PILLOW_DARK = (200, 205, 220)
BED_BLANKET = (200, 60, 70)
BED_BLANKET_DARK = (160, 44, 54)
BED_STRIPE = (240, 220, 120)

HEART_ART = [
    ".rr..rr.",
    "rrrrrrrr",
    "rrrrrrrr",
    ".rrrrrr.",
    "..rrrr..",
    "...rr...",
]
HEART_PAL = {"r": (236, 70, 100)}


def make_heart(scale: int = 3) -> pygame.Surface:
    return grid_surface(HEART_ART, HEART_PAL, scale)


def draw_bed(surface: pygame.Surface, left: int, bottom: int, width: int,
             art: int = BED_ART, pillow_right: bool = True) -> None:
    """Кровать сбоку: ножки, рама, матрас, подушка со стороны головы, одеяло.
    bottom — пол; width — ширина кровати в px (кратно art не обязательно)."""
    a = art
    legs_h = 2 * a
    frame_y = bottom - legs_h - 2 * a
    # ножки
    pygame.draw.rect(surface, BED_FRAME_DARK, (left, bottom - legs_h, 2 * a, legs_h))
    pygame.draw.rect(surface, BED_FRAME_DARK, (left + width - 2 * a, bottom - legs_h, 2 * a, legs_h))
    # рама
    pygame.draw.rect(surface, BED_FRAME, (left, frame_y, width, 2 * a))
    # матрас
    mattress = pygame.Rect(left, frame_y - 4 * a, width, 4 * a)
    pygame.draw.rect(surface, BED_MATTRESS, mattress)
    pygame.draw.rect(surface, BED_MATTRESS_DARK, (mattress.left, mattress.bottom - a, width, a))
    # подушка у головы
    pw = min(5 * a, width // 3)
    px = mattress.right - pw - a if pillow_right else mattress.left + a
    pillow = pygame.Rect(px, mattress.top + a // 2, pw, 3 * a)
    pygame.draw.rect(surface, BED_PILLOW, pillow, border_radius=a)
    pygame.draw.rect(surface, BED_PILLOW_DARK, pillow, 1, border_radius=a)
    # одеяло — от ног до подушки
    bw = width - pw - 3 * a
    bx = mattress.left + a if pillow_right else mattress.left + pw + 2 * a
    blanket = pygame.Rect(bx, mattress.top, max(a, bw), 4 * a)
    pygame.draw.rect(surface, BED_BLANKET, blanket)
    pygame.draw.rect(surface, BED_BLANKET_DARK, (blanket.left, blanket.bottom - a, blanket.width, a))
    stripe_x = blanket.left + blanket.width // 2 - a // 2
    pygame.draw.rect(surface, BED_STRIPE, (stripe_x, blanket.top, max(1, a // 2), blanket.height - a))


# --- Общее -----------------------------------------------------------------

def grid_surface(art: list[str], palette: dict, scale: int) -> pygame.Surface:
    """Рисунок из строк (1 символ = 1 пиксель) → поверхность с масштабом без сглаживания."""
    rows, cols = len(art), max(len(row) for row in art)
    surface = pygame.Surface((cols * scale, rows * scale), pygame.SRCALPHA)
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            color = palette.get(ch)
            if color:
                pygame.draw.rect(surface, (*color, 255), (x * scale, y * scale, scale, scale))
    return surface
