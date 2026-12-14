"""Арыг — сам питомец.

Только данные и реакция на действия. Никакого pygame и рисования:
рисованием занимается ui/, временем — сцена.

Новый сценарий не требует ухода за шкалами голода и энергии. Характер
выражается настроением, обидой и поведением, а не цифрами в HUD.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from enum import Enum

from aregagochi import config


class Mood(Enum):
    """Настроение Арыга — по нему ui/ выбирает цвет и морду."""

    HAPPY = "happy"
    NEUTRAL = "neutral"
    SAD = "sad"
    ANGRY = "angry"
    SLEEPING = "sleeping"


def clamp_stat(value: float) -> float:
    """Держать настроение в пределах 0..100."""
    return max(0.0, min(100.0, float(value)))


@dataclass
class Aryug:
    """Состояние Арыга. mood — 0..100, age_hours растёт всегда.

    last_seen_epoch — когда игрок последний раз был «рядом» (клик/поглаживание).
    По нему сцена включает режим обиды-игнора, если хозяина не было долго.
    """

    mood: float = config.START_MOOD
    age_hours: float = 0.0
    sleeping: bool = False
    last_seen_epoch: float = 0.0
    ignoring: bool = False          # включён ли режим «ты меня бросил»

    def touch(self) -> None:
        """Игрок проявился: сбросить игнор и запомнить время."""
        import time

        self.last_seen_epoch = time.time()
        if self.ignoring:
            self.ignoring = False

    def update(self, dt: float) -> None:
        """Тик времени: dt в секундах.

        Возраст растёт всегда, а настроение после временных вспышек само
        возвращается к спокойному уровню. Иначе один подзатыльник навсегда
        оставлял бы Арыга красным и злым даже после перезапуска.
        """
        self.age_hours += dt / 3600.0
        if not self.ignoring and not self.sleeping and self.mood < config.START_MOOD:
            self.mood = min(
                config.START_MOOD,
                self.mood + config.MOOD_RECOVERY_PER_SECOND * dt,
            )
        self.clamp()

    def clamp(self) -> None:
        self.mood = clamp_stat(self.mood)

    @property
    def mood_state(self) -> Mood:
        """Пороги — в config.py. Приоритет: сон > ярость > грусть > радость."""
        if self.sleeping:
            return Mood.SLEEPING
        if self.mood < config.MOOD_ANGRY_BELOW:
            return Mood.ANGRY
        if self.mood < config.MOOD_SAD_BELOW:
            return Mood.SAD
        if self.mood > config.MOOD_HAPPY_ABOVE:
            return Mood.HAPPY
        return Mood.NEUTRAL

    def is_alive(self) -> bool:
        """Арыг бессмертен — зато вечно недовольный."""
        return True

    def to_dict(self) -> dict:
        data = asdict(self)
        # Игнор — состояние текущего сеанса, а не часть сейва.
        data.pop("ignoring", None)
        return data

    @classmethod
    def from_dict(cls, data: dict | None) -> "Aryug":
        """Восстановить из сейва; неизвестные и битые поля не ломают игру."""
        pet = cls()
        names = {f.name for f in fields(cls)} - {"sleeping", "ignoring"}
        for key, value in (data or {}).items():
            if key not in names:
                continue
            try:
                import math
                if math.isfinite(float(value)):
                    setattr(pet, key, float(value))
            except (TypeError, ValueError, OverflowError):
                continue  # битое поле — пропускаем, дефолт надёжнее
        pet.sleeping = bool((data or {}).get("sleeping", False))
        # Режим игнора в сейв не пишем: после перезапуска Арыг всегда стартует
        # заново, но если last_seen давно — сцена включит игнор при первом кадре.
        pet.clamp()
        return pet
