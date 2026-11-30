"""Время портит всё: убывание статов Арыга со временем.

Отдельный класс (а не методы pet.py), чтобы все скорости деградации
крутились в одном месте — в config.py.

Грязь — это какашки И слюны. Чем больше её на экране, тем чаще Арыг
добавляет новую (mess_factor): не убираешь — он разбирается с этим сам,
и тебе всё меньше нравится.
"""

from __future__ import annotations

import random

from aregagochi import config
from aregagochi.core.pet import Aryug, Mood
from aregagochi.core.poop import PoopManager
from aregagochi.core.splats import SplatManager


class NeedsEngine:
    """Каждый тик: сытость ↓, энергия ↓ (во сне ↑), настроение ↓; Арыг шумит.

    update() возвращает строку-событие ("pooped" / "fart" / "spit" / "woken_up")
    или None — сцена превращает его в фразу через SassEngine, а «pooped» и
    «spit» — ещё и в какашку/слюну: ГДЕ они лягут, знает только сцена.
    """

    def __init__(self, pet: Aryug, poops: PoopManager, splats: SplatManager | None = None) -> None:
        self.pet = pet
        self.poops = poops
        self.splats = splats if splats is not None else SplatManager()
        self.slept_for = 0.0          # сколько секунд Арыг спит подряд (для «выспался сам»)

    def mess_factor(self) -> float:
        """Во сколько раз чаще Арыг гадит при текущем количестве грязи."""
        return min(config.MESS_CAP, 1.0 + config.MESS_ESCALATION * (self.poops.count + self.splats.count))

    def update(self, dt: float) -> str | None:
        h = dt / 3600.0
        pet = self.pet
        pet.update(dt)

        if pet.sleeping:
            self.slept_for += dt
            pet.hunger -= config.HUNGER_DECAY_PER_HOUR * config.SLEEP_HUNGER_FACTOR * h
            pet.energy += config.SLEEP_ENERGY_PER_HOUR * h
        else:
            self.slept_for = 0.0
            pet.hunger -= config.HUNGER_DECAY_PER_HOUR * h
            pet.energy -= config.ENERGY_DECAY_PER_HOUR * h

        pet.mood -= config.MOOD_DECAY_PER_HOUR * h
        pet.mood -= config.POOP_MOOD_PENALTY_PER_HOUR * self.poops.count * h
        pet.mood -= config.SPIT_MOOD_PENALTY_PER_HOUR * self.splats.count * h
        pet.clamp()

        # Выспался — встаёт сам и об этом сообщает.
        # Но только если он реально поспал хотя бы MIN_SLEEP_SECONDS: раньше питомец
        # с полной энергией «просыпался» в тот же кадр, в который его уложили,
        # и кнопка «Спать» не работала вообще.
        if pet.sleeping and pet.energy >= 99.9 and self.slept_for >= config.MIN_SLEEP_SECONDS:
            pet.sleeping = False
            return "woken_up"

        event = self._try_poop(dt)
        if event:
            return event
        return self._try_body_noise(dt)

    def _try_poop(self, dt: float) -> str | None:
        """Решает, что Арыг сейчас сходит. Саму какашку кладёт сцена."""
        if self.poops.count >= config.POOP_MAX_ON_SCREEN:
            return None
        chance = config.POOP_CHANCE_PER_SECOND * dt * self.mess_factor()
        # Сытый Арыг какает чаще — так устроен любой организм
        if self.pet.hunger > config.POOP_WELL_FED_ABOVE:
            chance *= config.POOP_WELL_FED_MULTIPLIER
        if random.random() < chance:
            return "pooped"
        return None

    def _try_body_noise(self, dt: float) -> str | None:
        """Пук — когда угодно; плевок — в ярости часто, в обычном состоянии — из вредности.
        Чем больше грязи на экране, тем чаще и то и другое (mess_factor)."""
        factor = self.mess_factor()
        angry = self.pet.mood_state is Mood.ANGRY
        base = config.SPIT_ANGRY_CHANCE_PER_SECOND if angry else config.SPIT_CHANCE_PER_SECOND
        if self.splats.count < config.SPIT_MAX_ON_SCREEN and random.random() < base * dt * factor:
            return "spit"
        if random.random() < config.FART_CHANCE_PER_SECOND * dt * factor:
            return "fart"
        return None
