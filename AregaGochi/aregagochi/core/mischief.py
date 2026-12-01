"""Короткие комедийные сцены: по одной за раз, без побочных эффектов в ОС.

Каждая сцена — это рисунок внутри оверлея Арыга. Никаких настоящих окон,
системных уведомлений и вмешательства в чужие процессы.
"""

import random

from aregagochi import config


class Mischief:
    KINDS = ("note", "twin", "tantrum", "peek", "update")
    DURATION = {"note": 8.0, "twin": 7.5, "tantrum": 5.5, "peek": 6.0, "update": 7.0}

    def __init__(self):
        self.remaining = random.uniform(*config.MISCHIEF_INTERVAL)
        self.kind: str | None = None
        self.elapsed = 0.0
        self.bag: list[str] = []

    def update(self, dt: float, available: bool = True) -> str | None:
        """Вернуть имя сцены только в момент старта; пропущенные не копятся."""
        if not available:
            if self.kind:
                self.finish()
            return None
        if self.kind:
            self.elapsed += dt
            if self.elapsed >= self.DURATION[self.kind]:
                self.finish()
            return None
        self.remaining -= dt
        if self.remaining > 0:
            return None
        if not self.bag:
            self.bag = list(self.KINDS)
            random.shuffle(self.bag)
        self.kind = self.bag.pop()
        self.elapsed = 0.0
        return self.kind

    def finish(self) -> None:
        self.kind = None
        self.elapsed = 0.0
        self.remaining = random.uniform(*config.MISCHIEF_INTERVAL)
