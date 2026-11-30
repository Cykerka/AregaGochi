"""Шрифты и перенос текста — общие помощники для ui/."""

from __future__ import annotations

from pathlib import Path

import pygame
import pygame.font

from aregagochi import config


def load_font(size: int) -> pygame.font.Font:
    """Шрифт: TTF из assets/fonts/, если есть, иначе шрифт pygame.

    Путь передаём как str(path) — pygame не всегда дружит с Path.
    Объект шрифта хранит компонент, который его использует.
    """
    path: Path | None = None
    if config.FONTS_DIR.is_dir():
        ttfs = sorted(config.FONTS_DIR.glob("*.ttf"))
        path = ttfs[0] if ttfs else None
    return pygame.font.Font(str(path) if path else None, size)


def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """Разбить текст на строки по словам, чтобы влез в max_width пикселей.

    pygame сам текст не переносит — без этого длинные фразы уезжают за экран.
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
