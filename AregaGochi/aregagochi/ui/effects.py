"""Пиксель-арт, нарисованный кодом: какашки, слюны, масло, терминал, облако пердежа.

Всё рисуется на маленькой сетке (1 «пиксель» = scale экранных пикселей) и
масштабируется без сглаживания — получается честный пиксель-арт. Полупрозрачных
пикселей нет: окно рабочего стола прозрачно только для чистого чёрного цвета,
поэтому «полупрозрачность» имитируется диттером (шахматными дырками) или её нет.
"""

from __future__ import annotations

import math
import random

import pygame

from aregagochi import config

TRANSPARENT = (0, 0, 0, 0)

GREEN = (122, 200, 96)
GREEN_DARK = (86, 160, 70)
STINK = (150, 200, 120)
FLY = (30, 30, 30)

# --- Какашка ----------------------------------------------------------------

# 12×12: . пусто, b коричневый, d тёмный, h блик
POOP_ART = [
    "....hh......",
    "...hbbd.....",
    "..hbbbbd....",
    ".hbbbbbdd...",
    "hbbbbbdbbd..",
    ".dhbbbbbbd..",
    "..hbbbbbbbd.",
    ".hbbbbbbbdd.",
    "hbbbbbbbbbd.",
    "hbbdbbbbbbd.",
    "dbbbbbbbbdd.",
    ".ddddddddd..",
]
POOP_PALETTES = {
    "fresh": {"b": (125, 85, 45), "d": (90, 62, 38), "h": (190, 140, 85)},
    "old": {"b": (98, 78, 62), "d": (66, 52, 44), "h": (140, 118, 100)},
}

_poop_cache: dict[tuple[str, int], pygame.Surface] = {}


def make_poop(stage: str = "fresh", scale: int | None = None) -> pygame.Surface:
    """Пиксельная какашка. stage: fresh / old."""
    scale = scale or config.POOP_PIXEL_SCALE
    key = (stage, scale)
    if key not in _poop_cache:
        _poop_cache[key] = _grid_surface(POOP_ART, POOP_PALETTES.get(stage, POOP_PALETTES["fresh"]), scale)
    return _poop_cache[key]


def draw_stink(surface: pygame.Surface, cx: int, top_y: int, t: float, scale: int) -> None:
    """Волнистые пунктирные линии «запаха», поднимающиеся вверх."""
    px = max(2, scale // 2)
    for i in range(3):
        base_x = cx + (i - 1) * 4 * scale
        for k in range(3):
            yy = top_y - ((t * 22 + k * 9 + i * 4) % 27)
            xx = base_x + math.sin(t * 2.2 + k * 1.7 + i) * 3 * scale
            pygame.draw.rect(surface, (*STINK, 255), (int(xx), int(yy), px, px))


def draw_flies(surface: pygame.Surface, cx: int, cy: int, t: float, radius: int) -> None:
    """Две мухи, кружащие над какашкой."""
    for i in range(2):
        ang = t * 3.1 + i * math.pi
        x = cx + math.cos(ang) * radius
        y = cy + math.sin(ang * 1.7 + i) * radius * 0.45 - 6
        pygame.draw.rect(surface, (*FLY, 255), (int(x), int(y), 3, 3))


# --- Слюна -------------------------------------------------------------------

SPLAT_BODY = (205, 235, 245)
SPLAT_HIGHLIGHT = (240, 252, 255)
SPLAT_RIM = (160, 200, 215)


_splat_cache: dict[int, pygame.Surface] = {}


def make_splat(seed: int, size: float = 1.0, scale: int | None = None) -> pygame.Surface:
    """Пятно слюны на «стекле». Форма детерминирована зерном — одна и та же после загрузки.

    Форма строится один раз и кэшируется по зерну; размер (вытирание) — масштабированием.
    """
    scale = scale or config.SPIT_PIXEL_SCALE
    base = _splat_cache.get(seed)
    if base is None:
        base = _splat_cache[seed] = _build_splat(seed, scale)
    if abs(size - 1.0) < 0.01:
        return base
    w = max(1, int(base.get_width() * size))
    h = max(1, int(base.get_height() * size))
    return pygame.transform.smoothscale(base, (w, h))


def _build_splat(seed: int, scale: int) -> pygame.Surface:
    rng = random.Random(seed)
    w, h = 30, 24
    grid = [[0] * w for _ in range(h)]  # 0 пусто, 1 тело, 2 блик, 3 кромка
    cx, cy = w // 2, h // 2

    def disc(px: int, py: int, r: int) -> None:
        for y in range(max(0, py - r), min(h, py + r + 1)):
            for x in range(max(0, px - r), min(w, px + r + 1)):
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    grid[y][x] = 1

    disc(cx, cy, rng.randint(5, 7))
    for _ in range(rng.randint(3, 5)):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(3, 7)
        disc(int(cx + math.cos(ang) * d), int(cy + math.sin(ang) * d * 0.7), rng.randint(2, 4))
    for _ in range(rng.randint(4, 7)):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(9, 13)
        px, py = int(cx + math.cos(ang) * d), int(cy + math.sin(ang) * d * 0.75)
        if 0 <= px < w and 0 <= py < h:
            grid[py][px] = 1

    for y in range(h):
        for x in range(w):
            if grid[y][x] == 1 and y < cy and x < cx and rng.random() < 0.5:
                grid[y][x] = 2
    for y in range(h):
        for x in range(w):
            if grid[y][x] != 1:
                continue
            edge = any(
                0 <= y + dy < h and 0 <= x + dx < w and grid[y + dy][x + dx] == 0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            )
            if edge:
                grid[y][x] = 3

    colors = {1: SPLAT_BODY, 2: SPLAT_HIGHLIGHT, 3: SPLAT_RIM}
    s = max(1, scale)
    surface = pygame.Surface((w * s, h * s), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            value = grid[y][x]
            if value:
                pygame.draw.rect(surface, (*colors[value], 255), (x * s, y * s, s, s))
    if len(_splat_cache) > 64:
        _splat_cache.clear()
    return surface


# --- Масло -------------------------------------------------------------------

BUTTER_BODY = (250, 205, 70)
BUTTER_TOP = (255, 235, 150)
BUTTER_SIDE = (210, 160, 40)
PLATE = (225, 225, 220)
PLATE_EDGE = (170, 170, 165)


def make_butter(bites_left: int, total: int, scale: int | None = None) -> pygame.Surface:
    """Кусок масла на тарелке. С каждым укусом слева становится короче, край рваный."""
    scale = scale or config.BUTTER_PIXEL_SCALE
    w, h = 18, 10
    surface = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    pygame.draw.rect(surface, (*PLATE, 255), (1 * scale, 8 * scale, 16 * scale, 1 * scale))
    pygame.draw.rect(surface, (*PLATE_EDGE, 255), (2 * scale, 9 * scale, 14 * scale, 1 * scale))

    eaten = max(0, total - bites_left)
    cols = max(0, 10 - eaten * 2)
    if cols > 0:
        x0, y0 = 4 * scale, 4 * scale
        width = cols * scale
        pygame.draw.rect(surface, (*BUTTER_BODY, 255), (x0, y0 + scale, width, 4 * scale))
        pygame.draw.rect(surface, (*BUTTER_TOP, 255), (x0, y0, width, scale))
        pygame.draw.rect(surface, (*BUTTER_SIDE, 255), (x0, y0 + 4 * scale, width, scale))
        if eaten > 0:  # рваный след от укусов: fill перезаписывает пиксели (в т.ч. альфу)
            for i in range(4):
                surface.fill(TRANSPARENT, (x0, y0 + i * scale, (i % 2) * scale, scale))
    return surface


# --- Фейковый терминал -------------------------------------------------------

TERMINAL_BG = (14, 18, 32)
TERMINAL_FG = (120, 240, 120)
TERMINAL_BORDER = (70, 200, 70)


def make_terminal(lines: list[str], font: pygame.font.Font) -> pygame.Surface:
    """Окошко «линуксового» терминала: тёмный фон, зелёный моноширинный текст."""
    line_h = font.get_linesize() + 2
    width = max(font.size(line)[0] for line in lines) + 20
    height = line_h * len(lines) + 16 + 10
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    surface.fill((*TERMINAL_BG, 255))
    pygame.draw.rect(surface, (*TERMINAL_BORDER, 255), surface.get_rect(), 2)
    pygame.draw.rect(surface, (*TERMINAL_BORDER, 255), (0, 0, width, 10))
    for i, line in enumerate(lines):
        img = font.render(line, False, TERMINAL_FG)  # без сглаживания — честные пиксели
        surface.blit(img, (10, 16 + i * line_h))
    return surface


# --- Пердёж -------------------------------------------------------------------

def draw_puff(frame: pygame.Surface, x: int, y: int, t: float, scale: int = 4) -> None:
    """Маленький пук: три зелёных пиксельных облачка, поднимаются и тают."""
    progress = min(1.0, t / 0.7)
    fade = 1.0 if progress < 0.7 else max(0.0, 1.0 - (progress - 0.7) / 0.3)
    for i in range(3):
        r = int((4 + 8 * progress) * (1 - i * 0.2) * fade)
        if r < 1:
            continue
        cx = x + (i - 1) * 6 * scale * (0.5 + progress)
        cy = y - progress * 30 - i * 4
        blob = _pixel_blob(r, GREEN, GREEN_DARK)
        blob = pygame.transform.scale(blob, (blob.get_width() * scale, blob.get_height() * scale))
        frame.blit(blob, blob.get_rect(center=(int(cx), int(cy))))


def draw_fart_cloud(frame: pygame.Surface, origin: tuple[int, int], progress: float,
                    seed: int, scale_px: int = 4) -> None:
    """Большой пук: зелёное облако расползается из origin на весь экран и тает.

    progress 0..1. Полупрозрачности нет (окно — с цветовым ключом), поэтому
    облако рисуем «дырчатым»: каждый второй пиксель внутри кляксы пропускаем —
    стол просвечивает сквозь шахматку, и это выглядит как пиксельный «туман».
    """
    rng = random.Random(seed)
    w, h = frame.get_size()
    ox, oy = origin
    max_dist = math.hypot(w, h) * 0.8
    for _ in range(26):
        ang = rng.uniform(0, 2 * math.pi)
        speed = rng.uniform(0.55, 1.0)
        base_r = rng.randint(5, 11)
        dist = max_dist * speed * min(1.0, progress * 1.25)
        cx = ox + math.cos(ang) * dist
        cy = oy + math.sin(ang) * dist * 0.8
        grow = min(1.0, progress * 2.5)
        shrink = 1.0 if progress < 0.7 else max(0.0, 1.0 - (progress - 0.7) / 0.3)
        r = base_r * grow * shrink
        if r < 1:
            continue
        blob = _pixel_blob(int(r), GREEN, GREEN_DARK, holes=True)
        blob = pygame.transform.scale(blob, (blob.get_width() * scale_px, blob.get_height() * scale_px))
        frame.blit(blob, blob.get_rect(center=(int(cx), int(cy))))


# --- Кровать, сердечки, рука ------------------------------------------------

BED_ART = 6                       # «пиксель» кровати, экранных px
BED_MATTRESS_H = 4 * BED_ART     # на какой высоте над полом лежит Арыг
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

HAND_ART = [
    "...ww...",
    "...ww...",
    "...ww...",
    "..wwww..",
    ".wwwwww.",
    ".wwwwww.",
    ".wwwwww.",
    "..wwww..",
]
HAND_PAL = {"w": (246, 214, 170)}


def make_heart(scale: int = 3) -> pygame.Surface:
    return grid_surface(HEART_ART, HEART_PAL, scale)


def make_hand(scale: int = 4) -> pygame.Surface:
    """Рука с пальцем вверх (указывает «вверх» до поворота)."""
    return grid_surface(HAND_ART, HAND_PAL, scale)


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


# --- Общее -------------------------------------------------------------------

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


def _grid_surface(art: list[str], palette: dict, scale: int) -> pygame.Surface:
    return grid_surface(art, palette, scale)


def _pixel_blob(radius: int, color: tuple[int, int, int], rim: tuple[int, int, int],
                holes: bool = False) -> pygame.Surface:
    """Круглая «пиксельная» клякса радиусом radius пикселей, с тёмной кромкой.

    holes=True — шахматные дырки внутри (имитация полупрозрачности для окна с цветовым ключом).
    """
    size = radius * 2 + 1
    small = pygame.Surface((size, size), pygame.SRCALPHA)
    for y in range(size):
        for x in range(size):
            dx, dy = x - radius, y - radius
            if dx * dx + dy * dy > radius * radius:
                continue
            if holes and (x + y) % 2 == 0:
                continue
            edge = dx * dx + dy * dy >= (radius - 1) * (radius - 1)
            pygame.draw.rect(small, (*(rim if edge else color), 255), (x, y, 1, 1))
    return small
