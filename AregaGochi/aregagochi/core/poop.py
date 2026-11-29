"""Какашки. Святое право Арыга — гадить там, где хочет.

Отдельный модуль, потому что это целая подсистема: спавн, позиции,
штрафы настроения, уборка, сохранение.

Размер какашки задаётся В МОМЕНТ появления (size = размер Арыга в это время):
большой Арыг — большие какашки. Уже лежащие от изменения размера Арыга не меняются.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass


@dataclass
class Poop:
    """Одна какашка. x, y — в ДОЛЯХ экрана (0..1), age — возраст в секундах,
    size — во сколько раз крупнее обычной (равен масштабу Арыга, когда он сходил)."""

    x: float
    y: float
    age: float = 0.0
    size: float = 1.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Poop":
        return cls(
            x=float(data["x"]),
            y=float(data["y"]),
            age=float(data.get("age", 0.0)),
            size=max(0.3, float(data.get("size", 1.0) or 1.0)),
        )


class PoopManager:
    """Список какашек и правила их появления."""

    # Где разрешено гадить: по полу экрана, не на Арыге и не под кнопками
    SPAWN_X = (0.12, 0.88)
    SPAWN_Y = (0.74, 0.86)

    def __init__(self) -> None:
        self.items: list[Poop] = []

    @property
    def count(self) -> int:
        return len(self.items)

    def spawn(self, x: float | None = None, y: float | None = None, size: float = 1.0) -> Poop:
        """Появление какашки. x, y — в долях экрана; без них — случайная точка пола.
        size — размер (масштаб «пикселя» какашки относительно обычной)."""
        poop = Poop(
            random.uniform(*self.SPAWN_X) if x is None else x,
            random.uniform(*self.SPAWN_Y) if y is None else y,
            size=max(0.3, float(size or 1.0)),
        )
        self.items.append(poop)
        return poop

    def update(self, dt: float) -> None:
        for poop in self.items:
            poop.age += dt

    def clean_all(self) -> int:
        """Убрать все. Возвращает количество — Арыг будет мстить пропорционально."""
        count = self.count
        self.items.clear()
        return count

    def to_dict(self) -> list:
        return [poop.to_dict() for poop in self.items]

    @classmethod
    def from_dict(cls, data) -> "PoopManager":
        manager = cls()
        for item in data or []:
            try:
                manager.items.append(Poop.from_dict(item))
            except (KeyError, TypeError, ValueError):
                continue  # битая запись — выкинули, игру не ломаем
        return manager
