"""Действия игрока по Арыгу.

Логика «что делает кнопка» — здесь; ui/ только вызывает apply().
Каждое действие возвращает СТРОКУ-СОБЫТИЕ (имя категории фраз из
data/phrases.json), по которой Арыг подберёт ответ.
"""

from __future__ import annotations

from enum import Enum, auto

from aregagochi import config
from aregagochi.core.pet import Aryug, clamp_stat
from aregagochi.core.poop import PoopManager


class Action(Enum):
    FEED = auto()   # покормить
    PLAY = auto()   # поиграть
    SLEEP = auto()  # уложить спать / разбудить
    CLEAN = auto()  # убрать какашки
    BUTTER = auto()  # достать масло (ритуал запускает сцена)


def apply(action: Action, pet: Aryug, poops: PoopManager) -> str:
    """Применить действие к Арыгу. Возвращает событие для sass-движка.

    События совпадают с категориями фраз: feed_ok, feed_refused, play_ok,
    too_tired, sleep_command, woken_up, cleaned, nothing_to_clean, sleeping, butter_start.
    """
    if action is Action.BUTTER:
        pet.sleeping = False
        return "butter_start"

    if action is Action.FEED:
        if pet.sleeping:
            return "sleeping"
        if pet.hunger > config.FEED_REFUSE_ABOVE:
            return "feed_refused"
        pet.hunger = clamp_stat(pet.hunger + config.FEED_HUNGER)
        return "feed_ok"

    if action is Action.PLAY:
        if pet.sleeping:
            return "sleeping"
        if pet.energy < config.PLAY_TIRED_BELOW:
            return "too_tired"
        pet.mood = clamp_stat(pet.mood + config.PLAY_MOOD_GAIN)
        pet.energy = clamp_stat(pet.energy - config.PLAY_ENERGY_COST)
        return "play_ok"

    if action is Action.SLEEP:
        if pet.sleeping:
            pet.sleeping = False
            return "woken_up"
        pet.sleeping = True
        return "sleep_command"

    if action is Action.CLEAN:
        if poops.count == 0:
            return "nothing_to_clean"
        poops.clean_all()
        return "cleaned"

    raise ValueError(f"Неизвестное действие: {action!r}")
