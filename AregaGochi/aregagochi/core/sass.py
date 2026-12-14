"""Движок наглости: Арыг веселит, бесит и ругается.

Сами фразы лежат в data/phrases.json (категории = имена событий).
Здесь — только логика: КОГДА и ЧТО говорить.

Кроссплатформенно важно: JSON открывать строго с encoding="utf-8",
иначе на Windows cp1251 превратит все маты в кракозябры.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from aregagochi import config

# Если phrases.json потерялся или битый — Арыг всё равно что-то скажет
FALLBACK_PHRASES: dict[str, list[str]] = {
    "rude": [
        "Арыг смотрит на тебя с презрением.",
        "(Арыг демонстративно молчит. Это хуже ругани.)",
    ]
}

# Из каких категорий Арыг болтает без причины (все есть в data/phrases.json)
IDLE_CATEGORIES = (
    "bored", "joke", "rude", "linux", "butter", "antivirus",
    "hack", "gaming", "friends", "gremlin", "romance",
)


class SassEngine:
    """Подбирает Арыгу фразу по событию или просто так — из вредности."""

    def __init__(self, phrases_path: Path | None = None) -> None:
        self.phrases_path = Path(phrases_path) if phrases_path else config.PHRASES_FILE
        self.categories: dict[str, list[str]] = self._load()
        self.cooldown = 0.0
        self.last: str | None = None

    # --- Загрузка ---------------------------------------------------------

    def _load(self) -> dict[str, list[str]]:
        try:
            with open(self.phrases_path, encoding="utf-8-sig") as f:
                data = json.load(f)
            cats = {
                str(key): [str(p) for p in phrases]
                for key, phrases in data.get("categories", {}).items()
                if isinstance(phrases, list) and phrases and all(isinstance(p, str) and p.strip() for p in phrases)
            }
        except (OSError, ValueError, AttributeError):
            cats = {}
        cats.setdefault("rude", list(FALLBACK_PHRASES["rude"]))
        return cats

    # --- Логика -----------------------------------------------------------

    def update(self, dt: float) -> None:
        self.cooldown = max(0.0, self.cooldown - dt)

    def on_event(self, event: str) -> str:
        """Реакция на действие игрока. Игнорирует паузу — события важнее."""
        category = event if event in self.categories else "rude"
        text = self._pick(category)
        self.cooldown = config.SASS_COOLDOWN_SECONDS
        return text

    def idle_quip(self, dt: float) -> str | None:
        """Фоновая болтовня: только когда пауза прошла и звёзды сошлись."""
        if self.cooldown > 0:
            return None
        if random.random() >= config.IDLE_QUIP_PER_SECOND * dt:
            return None
        available = [c for c in IDLE_CATEGORIES if c in self.categories] or ["rude"]
        text = self._pick(random.choice(available))
        self.cooldown = config.SASS_COOLDOWN_SECONDS
        return text

    def _pick(self, category: str) -> str:
        phrases = self.categories.get(category) or self.categories["rude"]
        choices = [p for p in phrases if p != self.last] or phrases
        self.last = random.choice(choices)
        return self.last
