"""Шрифты и перенос текста — общие помощники для ui/."""

from __future__ import annotations

import sys
from pathlib import Path

import pygame
import pygame.font

from aregagochi import config

_cache: dict[tuple[int, bool], pygame.font.Font] = {}

# Моноширинные шрифты для «терминала»: сначала из assets/fonts/, потом системные
MONO_CANDIDATES: tuple[Path, ...] = (
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/lucon.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
    Path("/usr/share/fonts/TTF/DejaVuSansMono.ttf"),
)


def load_font(size: int, mono: bool = False) -> pygame.font.Font:
    """Шрифт: пиксельный TTF из assets/fonts/, если есть, иначе шрифт pygame.

    mono=True — моноширинный (для терминала). Путь передаём как str(path) —
    pygame не всегда дружит с Path. Шрифты кэшируются по (размер, mono).
    """
    key = (size, mono)
    if key in _cache:
        return _cache[key]

    path: Path | None = None
    if mono:
        path = next((p for p in MONO_CANDIDATES if p.is_file()), None)
    if path is None and config.FONTS_DIR.is_dir():
        ttfs = sorted(config.FONTS_DIR.glob("*.ttf"))
        path = ttfs[0] if ttfs else None
    font = pygame.font.Font(str(path), size) if path else pygame.font.Font(None, size)
    _cache[key] = font
    return font


def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """Разбить текст на строки по словам, чтобы влез в max_width пикселей.

    pygame сам текст не переносит — без этого длинные матюки уезжают за экран.
    """
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines
