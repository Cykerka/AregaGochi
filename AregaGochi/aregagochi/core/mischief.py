"""Короткие комедийные сцены: по одной за раз, без побочных эффектов в ОС.

Каждая сцена — это рисунок внутри оверлея Арыга. Никаких настоящих окон,
системных уведомлений и вмешательства в чужие процессы.

«Страшные» шутки (файлы, глитч, синий экран) выдаются отдельно и редко:
даже если пользователь просил «как вирус», ломать ничего нельзя, поэтому
тяжёлые сцены идут не чаще одного раза в MISCHIEF_SHOCK_COOLDOWN.
"""

import random

from aregagochi import config


class Mischief:
    KINDS = ("note", "twin", "tantrum", "peek", "update",
             "files", "glitch", "bsod", "taskmgr")
    DURATION = {
        "note": 8.0,
        "twin": 7.5,
        "tantrum": 5.5,
        "peek": 6.0,
        "update": 7.0,
        "files": 9.0,
        "glitch": 2.6,
        "bsod": 3.4,
        "taskmgr": 10.0,
    }

    def __init__(self):
        self.remaining = random.uniform(*config.MISCHIEF_INTERVAL)
        self.kind: str | None = None
        self.elapsed = 0.0
        self.bag: list[str] = []
        self.shock_cooldown = random.uniform(*config.MISCHIEF_SHOCK_COOLDOWN)

    def update(self, dt: float, available: bool = True) -> str | None:
        """Вернуть имя сцены только в момент старта; пропущенные не копятся."""
        self.shock_cooldown = max(0.0, self.shock_cooldown - dt)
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
            self.bag = [
                kind for kind in self.KINDS
                if kind not in config.MISCHIEF_SHOCK_KINDS or self.shock_cooldown <= 0
            ]
            random.shuffle(self.bag)
        self.kind = self.bag.pop()
        self.elapsed = 0.0
        if self.kind in config.MISCHIEF_SHOCK_KINDS:
            self.shock_cooldown = random.uniform(*config.MISCHIEF_SHOCK_COOLDOWN)
        return self.kind

    def finish(self) -> None:
        self.kind = None
        self.elapsed = 0.0
        self.remaining = random.uniform(*config.MISCHIEF_INTERVAL)
