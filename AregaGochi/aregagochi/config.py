"""Константы игры и кроссплатформенные пути.

ЕДИНСТВЕННОЕ место в проекте, которое знает про файловую систему.
Остальные модули получают готовые Path отсюда.

Правила (подробнее — ARCHITECTURE.md):
  * пути только через pathlib.Path — никаких "assets\\\\sprites" в коде;
  * никаких абсолютных путей: всё от корня проекта или домашней папки;
  * любое чтение файлов — с encoding="utf-8".
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# --- Окно и время --------------------------------------------------------

WINDOW_SIZE = (480, 640)   # вертикальный экран, как у классических тамагочи
FPS = 60

# A normal launch is quiet on every OS. Explicitly opt into accelerated testing.
PROFILE = os.environ.get("AREGAGOCHI_PROFILE", "release").lower()
DEV_MODE = PROFILE == "dev"
SHOW_CONTROLS = DEV_MODE and os.environ.get("AREGAGOCHI_CONTROLS") == "1"
MISCHIEF_INTERVAL = (8.0, 17.0) if DEV_MODE else (55.0, 140.0)
STOP_REQUEST_NAME = "stop-request.txt"

# --- Игровой баланс ------------------------------------------------------
# Убывание статов — за ЧАС реального времени. Подобрано так, чтобы за пару
# минут игры уже было видно, как Арыг скисает.

HUNGER_DECAY_PER_HOUR = 40.0      # 100 → 0 примерно за 2,5 часа
ENERGY_DECAY_PER_HOUR = 25.0
MOOD_DECAY_PER_HOUR = 15.0
SLEEP_HUNGER_FACTOR = 0.5         # во сне голодает вдвое медленнее
SLEEP_ENERGY_PER_HOUR = 240.0     # во сне заряжается быстрее, чем тратит
MIN_SLEEP_SECONDS = 2.0          # минимум, прежде чем Арыг может сам проснуться («выспался»)

FEED_HUNGER = 30.0                # +сытость за кормление
FEED_REFUSE_ABOVE = 85.0          # сытее этого — откажется и нахамит
PLAY_MOOD_GAIN = 20.0
PLAY_ENERGY_COST = 15.0
PLAY_TIRED_BELOW = 20.0           # меньше энергии — «слишком устал»

POOP_CHANCE_PER_SECOND = 0.02 if DEV_MODE else 0.002
POOP_WELL_FED_ABOVE = 60.0        # пока сытость выше этого...
POOP_WELL_FED_MULTIPLIER = 2.0    # ...шанс удваивается
POOP_MAX_ON_SCREEN = 5
POOP_MOOD_PENALTY_PER_HOUR = 6.0  # штраф настроения за каждую какашку

FART_CHANCE_PER_SECOND = 0.03 if DEV_MODE else 0.004
SPIT_ANGRY_CHANCE_PER_SECOND = 0.06 if DEV_MODE else 0.015
SPIT_MAX_ON_SCREEN = 8
SPIT_CHANCE_PER_SECOND = 0.012 if DEV_MODE else 0.001

SASS_COOLDOWN_SECONDS = 5.0 if DEV_MODE else 24.0
IDLE_QUIP_PER_SECOND = 0.075 if DEV_MODE else 0.006
SASS_BUBBLE_SECONDS = 4.0 if DEV_MODE else 2.2

# --- Дерзость: подзатыльник, игнор, драма при выходе, требования -------------

SLAP_MOOD_PENALTY = 12.0         # подзатыльник: насколько обиделся
SLAP_SPIT_CHANCE = 0.6            # с какой вероятностью в отместку харкнёт
IGNORE_AFTER_HOURS = 4.0         # сколько часов хозяина не было → режим «ты меня бросил»
IGNORE_MIN_SECONDS = 6.0          # минимум секунд обиды, прежде чем можно помириться
MAX_SULK_SECONDS = 12.0           # потолок обиды на подзатыльник (было 6)

# Танец под музыку (Windows): аудиосессии системы через WinAPI.
MUSIC_DANCE_CHANCE = 0.5          # шанс начать танец при проверке, если музыка играет
MUSIC_DANCE_SECONDS = 6.0         # сколько танцует
MUSIC_CHECK_COOLDOWN = 20.0       # не проверять чаще, чем раз в N секунд

AUTOSAVE_EVERY_SECONDS = 60.0

# --- Питомец на всём рабочем столе ---------------------------

DESKTOP_PET_HEIGHT = 180          # компактный питомец, а не крупная фигура поверх приложений
DESKTOP_FLOOR_MARGIN = 6          # отступ ног от нижнего края (верх панели задач)
PET_SCALE_MIN, PET_SCALE_MAX, PET_SCALE_STEP = 0.5, 3.0, 0.15   # колесо мыши / меню
GRAVITY = 2200.0                 # px/с² — падение после броска
BOUNCE_RESTITUTION = 0.35        # насколько сильно отскакивает от пола
LAND_SQUASH_SECONDS = 0.18       # «плюх» при приземлении
DROP_SAY_HEIGHT = 60.0           # с какой высоты падение считается обидным
WALK_SPEED = 90.0                # px/с — гуляет
WALK_SPEED_ANGRY = 160.0         # px/с — мечется, когда бесится
WALK_PAUSE_RANGE = (3.0, 9.0)    # сколько секунд стоит перед новой целью
RUN_SPEED = 230.0
RUN_CHANCE = 0.35 if DEV_MODE else 0.08
DESKTOP_HOP_INTERVAL = (7.0, 13.0) if DEV_MODE else (24.0, 55.0)
DESKTOP_HOP_SECONDS = 0.65
DESKTOP_HOP_HEIGHT = 76.0
NEGLECT_THRESHOLDS = (22.0, 45.0, 80.0) if DEV_MODE else (180.0, 480.0, 1200.0)
RAMPAGE_SPEED = (340.0, 540.0)
RAMPAGE_HOP_HEIGHT = (95.0, 155.0)
RAMPAGE_HOP_INTERVAL = (3.2, 1.8)
RAMPAGE_QUIP_INTERVAL = 11.0 if DEV_MODE else 55.0
PETTED_MOOD = 5.0                # +настроение за поглаживание (клик без перетаскивания)
PET_SPAM_CLICKS, PET_SPAM_WINDOW = 6, 2.0   # кликов за N секунд — «хватит!»
FIRST_APPEAR_DELAY = (4.0, 10.0) if DEV_MODE else (45.0, 110.0)
VANISH_INTERVAL = (18.0, 48.0) if DEV_MODE else (100.0, 240.0)
VANISH_WARNING_SECONDS = 0.8 if DEV_MODE else 0.0
VANISH_DURATION = (1.2, 3.8) if DEV_MODE else (3.0, 8.0)
VANISH_HOP_HEIGHT = (80.0, 150.0)

# --- Грязь: какашки, слюны, эскалация -----------------------------------

POOP_PIXEL_SCALE = 6             # размер «пикселя» какашки (рисунок 12×12 → 72×72)
SPIT_PIXEL_SCALE = 4             # слюна (рисунок ~28×22 → ~112×88)
BUTTER_PIXEL_SCALE = 4           # масло
WIPE_RADIUS = 28                 # радиус «тряпки» при вытирании слюны
WIPE_LEFTOVER = 0.15             # слюна стёрта, когда осталось < 15% пикселей
MESS_ESCALATION = 0.45           # во столько раз растёт шанс на каждую единицу грязи
MESS_CAP = 6.0                   # потолок эскалации
SPIT_MOOD_PENALTY_PER_HOUR = 4.0 # слюны тоже портят настроение
ICON_GRAB_RANGE = 90             # px — на таком расстоянии от руки берёт иконку
ICON_GRAB_CHANCE = 0.35          # шанс за проверку (раз в 2 с), если иконка рядом
ICON_CARRY_RANGE = (8.0, 20.0)   # сколько секунд несёт файл, прежде чем бросить
ICON_CHECK_EVERY = 2.0           # как часто смотреть по сторонам

# --- Панель управления (вместо правого клика) ------------------------------

PANEL_SHOW_SPEED = 6.0            # как быстро выезжает (доля в секунду)
PANEL_HIDE_SPEED = 4.0
PANEL_HIDE_DELAY = 2.5            # секунд без причин показывать, прежде чем спрятать
PANEL_NEAR_PET = 150              # px — мышь так близко к Арыгу → показать
PANEL_BOTTOM_STRIP = 110          # px — мышь у нижнего края экрана → показать
PANEL_FIRST_SHOW = 8.0            # показать сразу после запуска на N секунд (чтобы заметили)

# --- Анимация падения ---------------------------------------------------------

FALL_SPIN_PER_VX = 0.25           # град/с кувырка на каждый px/с горизонтальной скорости броска
FALL_SPIN_MAX = 540.0             # предел кувырка, град/с
FALL_STRETCH_MAX = 0.18           # растяжение спрайта до 18% при быстром падении
FALL_SETTLE_SECONDS = 0.35        # выравнивание после приземления
FALL_TRAIL_EVERY = 0.035          # секунд между «призраками» следа
DUST_COUNT = 12                   # пылинок при ударе о пол
BURST_MIN_HEIGHT = 150            # px — с такой высоты «БАМ!»
PARTICLE_GRAVITY = 700.0
PARTICLE_MAX = 240
MAX_THROW_SPEED = 2600.0          # px/с — предел скорости броска
THROW_SAMPLE_SECONDS = 0.12       # по каким последним миллисекундам мыши считаем скорость броска
MAX_BOUNCES = 3                   # отскоков от пола при жёстком приземлении

# --- Живость: походка, дыхание, взгляд -------------------------------------

WALK_HOP_PX = 4                   # высота «шага» при ходьбе
WALK_HOP_RATE = 9.0               # шагов в секунду
WALK_LEAN_DEG = 2.5               # наклон вперёд при ходьбе
WALK_STEP_DUST_EVERY = 0.28       # пыль из-под ног
BREATH_RATE = 2.2                 # дыхание стоя (подскок на 1 px)
LOOK_AROUND_RANGE = (2.0, 5.0)   # как часто оглядывается, стоя
STRETCH_INTERVAL = (60.0, 150.0) # как часто потягивается
STRETCH_SECONDS = 0.8
HEART_COUNT = 5                   # сердечки за поглаживание
ANGRY_JITTER_PX = 1

# --- Сон и кровать ---------------------------------------------------------

SLEEP_TALK_RANGE = (7.0, 14.0)    # как часто бормочет во сне
SLEEP_TALK_SECONDS = 3.0

# --- Ярлыки на рабочем столе --------------------------------------------------

ICON_TALK_CHANCE = 0.3            # шанс вместо обычной цели пойти к ярлыку
POINT_SECONDS = 4.5               # сколько тычет пальцем и спрашивает
ICON_CACHE_SECONDS = 30.0        # сколько держим список иконок в памяти

# --- Масло и номера ------------------------------------------------------

BUTTER_EAT_INTERVAL = (90.0, 240.0) if DEV_MODE else (300.0, 600.0)
BUTTER_SIT_SECONDS = 0.8
BUTTER_BITE_SECONDS = 0.7
BUTTER_BITES = 4
BUTTER_HUNGER_PER_BITE = 4.0
PET_BLINK_INTERVAL = 4.2
PET_BLINK_SECONDS = 0.16
BUTTER_CHEW_SECONDS = 0.24
COMEDY_PAUSE_SECONDS = 2.0        # пауза между завязкой и финалом
COMEDY_CARD_SECONDS = 5.0         # сколько времени читать финальную плашку
BUTTER_MOOD = 20.0
BIG_FART_SECONDS = 2.6                # длительность «эффекта на весь экран»
HACK_SHOW_INTERVAL = (120.0, 300.0) if DEV_MODE else (600.0, 1200.0)
HACK_SHOW_SECONDS = 3.5
DANCE_CHANCE_PER_SECOND = 0.02        # когда настроение > 90

# --- Пороги настроения (core/pet.py::Mood) --------------------------------

MOOD_HAPPY_ABOVE = 75.0
MOOD_SAD_BELOW = 50.0
MOOD_ANGRY_BELOW = 25.0
HUNGER_ANGRY_BELOW = 10.0
HUNGER_SAD_BELOW = 35.0
HUNGER_HAPPY_ABOVE = 60.0

# --- Пути ----------------------------------------------------------------

# Корень проекта: .../AregaGochi. Собирается от расположения ЭТОГО файла,
# а не от текущей рабочей папки — поэтому одинаков на Windows и Linux.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

ASSETS_DIR = PROJECT_ROOT / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
ARYUG_SPRITES_DIR = SPRITES_DIR / "aryug"
ARYUG_DEFAULT_SPRITE = ARYUG_SPRITES_DIR / "aryg.png"
ARYUG_EXPRESSIONS = {name: ARYUG_SPRITES_DIR / f"aryg_{name}.png" for name in ("blink", "chew", "surprised", "rage")}
ITEMS_SPRITES_DIR = SPRITES_DIR / "items"
EFFECTS_SPRITES_DIR = SPRITES_DIR / "effects"
FONTS_DIR = ASSETS_DIR / "fonts"
SOUNDS_DIR = ASSETS_DIR / "sounds"

DATA_DIR = PROJECT_ROOT / "data"
PHRASES_FILE = DATA_DIR / "phrases.json"

SAVE_FILE_NAME = "aryug_save.json"


def get_save_dir() -> Path:
    """Папка сохранений — СВОЯ для каждой ОС, вне папки проекта.

    Windows: %APPDATA%/AregaGochi
    Linux:   ~/.local/share/AregaGochi  (или $XDG_DATA_HOME/AregaGochi)
    macOS:   ~/Library/Application Support/AregaGochi

    Зачем не в папке проекта: проект может лежать в Program Files или
    в read-only mount — писать туда нельзя. Папку не создаёт, этим
    занимается savegame.save().
    """
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "AregaGochi"
