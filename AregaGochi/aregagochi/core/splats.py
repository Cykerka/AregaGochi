"""Слюны на «экране». Арыг харкается — на стекле остаётся пятно, которое ты вытираешь.

Здесь только данные (позиции в долях экрана, зерно формы, сколько пикселей осталось);
рисует их ui/effects.py, а вытирает сцена.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field


@dataclass
class Splat:
    x: float                     # доли ширины экрана
    y: float                     # доли высоты
    seed: int = 0                # зерно формы — чтобы пятно было одним и тем же после загрузки
    size: float = 1.0            # масштаб пятна
    leftover: float = 1.0        # доля оставшихся пикселей (1.0 — целое)
    age: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Splat":
        return cls(
            x=float(data["x"]),
            y=float(data["y"]),
            seed=int(data.get("seed", 0)),
            size=float(data.get("size", 1.0)),
            leftover=float(data.get("leftover", 1.0)),
            age=float(data.get("age", 0.0)),
        )


class SplatManager:
    """Список слюн и правила их появления."""

    # Где на экране может появиться пятно (в долях) — не по краям
    SPAWN_X = (0.08, 0.92)
    SPAWN_Y = (0.12, 0.80)

    def __init__(self) -> None:
        self.items: list[Splat] = []

    @property
    def count(self) -> int:
        return len(self.items)

    def spawn(self, x: float | None = None, y: float | None = None, size: float | None = None) -> Splat:
        splat = Splat(
            x=random.uniform(*self.SPAWN_X) if x is None else x,
            y=random.uniform(*self.SPAWN_Y) if y is None else y,
            seed=random.randrange(1 << 30),
            size=random.uniform(0.8, 1.3) if size is None else size,
        )
        self.items.append(splat)
        return splat

    def remove(self, splat: Splat) -> None:
        try:
            self.items.remove(splat)
        except ValueError:
            pass

    def update(self, dt: float) -> None:
        for splat in self.items:
            splat.age += dt

    def to_dict(self) -> list:
        return [splat.to_dict() for splat in self.items]

    @classmethod
    def from_dict(cls, data) -> "SplatManager":
        manager = cls()
        for item in data or []:
            try:
                manager.items.append(Splat.from_dict(item))
            except (KeyError, TypeError, ValueError):
                continue
        return manager
