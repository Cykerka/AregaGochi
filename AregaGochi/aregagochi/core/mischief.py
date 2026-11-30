"""Bounded comic scenes: one performance at a time, no OS side effects."""

import random

from aregagochi import config


class Mischief:
    KINDS = ("note", "twin", "tantrum", "peek")
    DURATION = {"note": 8.0, "twin": 7.5, "tantrum": 5.5, "peek": 6.0}

    def __init__(self):
        self.remaining = random.uniform(*config.MISCHIEF_INTERVAL)
        self.kind: str | None = None
        self.elapsed = 0.0
        self.bag: list[str] = []

    def update(self, dt: float, available: bool = True) -> str | None:
        """Return the scene name only at its start; do not queue missed scenes."""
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
