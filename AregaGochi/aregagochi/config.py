"""Константы и кроссплатформенные пути AregaGochi.

ЕДИНСТВЕННОЕ место в проекте, которое знает про файловую систему.
Остальные модули получают готовые Path отсюда.

Правила (подробнее — ARCHITECTURE.md):
  * пути только через pathlib.Path;
  * никаких абсолютных путей: всё от корня проекта или домашней папки;
  * любое чтение файлов — с encoding="utf-8".
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from aregagochi import RELEASE_VERSION

# --- Приложение -----------------------------------------------------------

APP_NAME = "AregaGochi"
APP_TITLE = "Арыг"
APP_ID = "aregagochi"
APP_VERSION = RELEASE_VERSION

# --- Окно и время ---------------------------------------------------------

WINDOW_SIZE = (480, 640)   # только для отладочного режима --window
FPS = 60

# Обычный запуск тихий. Ускоренный профиль включается явно:
#   AREGAGOCHI_PROFILE=dev ./scripts/run_linux.sh
PROFILE = os.environ.get("AREGAGOCHI_PROFILE", "release").lower()
DEV_MODE = PROFILE == "dev"
MISCHIEF_INTERVAL = (8.0, 17.0) if DEV_MODE else (55.0, 140.0)

# «Страшные» шутки (фейковый синий экран, глитч, файлы) — редко, чтобы не мешать.
# Обычные подколы идут своим чередом, а тяжёлая шутка — не чаще одного раза в окно.
MISCHIEF_SHOCK_COOLDOWN = (25.0, 45.0) if DEV_MODE else (600.0, 900.0)
MISCHIEF_SHOCK_KINDS = ("files", "glitch", "bsod", "taskmgr")

STOP_REQUEST_NAME = "stop-request.txt"

# --- Характер -------------------------------------------------------------

START_MOOD = 70.0
MOOD_HAPPY_ABOVE = 75.0
MOOD_SAD_BELOW = 50.0
MOOD_ANGRY_BELOW = 30.0

PETTED_MOOD = 8.0
SLAP_MOOD_PENALTY = 15.0
MAX_SULK_SECONDS = 12.0
SLAP_SULK_SECONDS = 2.2             # сколько обиженно стоит перед уходом
SLAP_STORM_SPEED = 780.0            # px/s — обиженная походка к краю экрана
SLAP_LEAVE_SECONDS = (70.0, 170.0)  # сколько Арыг не возвращается после обиды

IGNORE_AFTER_HOURS = 4.0           # сколько хозяина не было → «ты меня бросил»
IGNORE_MOOD_DECAY_PER_HOUR = 12.0  # пока игнорирует, настроение медленно падает
IGNORE_MOOD_FLOOR = 22.0           # но не ниже: обида не должна копить вечную злость
MOOD_RECOVERY_PER_SECOND = 0.10    # временные эмоции сами отходят, сейв не портится

# --- Реплики --------------------------------------------------------------

SASS_COOLDOWN_SECONDS = 5.0 if DEV_MODE else 24.0
IDLE_QUIP_PER_SECOND = 0.075 if DEV_MODE else 0.006
SASS_BUBBLE_SECONDS = 4.0 if DEV_MODE else 2.2

# --- Музыка ---------------------------------------------------------------

MUSIC_DANCE_CHANCE = 0.5
MUSIC_DANCE_SECONDS = 6.0
MUSIC_CHECK_COOLDOWN = 20.0
DANCE_CHANCE_PER_SECOND = 0.02     # если настроение очень хорошее — танцует и без музыки

AUTOSAVE_EVERY_SECONDS = 60.0

# --- Питомец на рабочем столе --------------------------------------------

DESKTOP_PET_HEIGHT = 180
DESKTOP_FLOOR_MARGIN = 6
PET_SCALE_MIN, PET_SCALE_MAX = 0.5, 3.0

GRAVITY = 2200.0
BOUNCE_RESTITUTION = 0.35
LAND_SQUASH_SECONDS = 0.18
DROP_SAY_HEIGHT = 60.0

WALK_SPEED = 90.0
WALK_SPEED_ANGRY = 160.0
WALK_PAUSE_RANGE = (3.0, 9.0)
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

PET_SPAM_CLICKS, PET_SPAM_WINDOW = 6, 2.0

FIRST_APPEAR_DELAY = (2.0, 6.0)
VANISH_INTERVAL = (18.0, 48.0) if DEV_MODE else (100.0, 240.0)
VANISH_WARNING_SECONDS = 1.0
VANISH_DURATION = (1.2, 3.8) if DEV_MODE else (3.0, 8.0)
VANISH_HOP_HEIGHT = (80.0, 150.0)

# --- Слежка за курсором ---------------------------------------------------

CURSOR_CHASE_INTERVAL = (12.0, 30.0) if DEV_MODE else (45.0, 120.0)
CURSOR_CHASE_SECONDS = 3.5
CURSOR_CHASE_STOP_DISTANCE = 90

# --- Следы ----------------------------------------------------------------

FOOTPRINT_EVERY = 0.22
FOOTPRINT_LIFETIME = 4.0
FOOTPRINT_MAX = 40

# --- Падение и частицы ----------------------------------------------------

FALL_SPIN_PER_VX = 0.25
FALL_SPIN_MAX = 540.0
FALL_STRETCH_MAX = 0.18
FALL_SETTLE_SECONDS = 0.35
FALL_TRAIL_EVERY = 0.035
DUST_COUNT = 12
BURST_MIN_HEIGHT = 150
PARTICLE_GRAVITY = 700.0
PARTICLE_MAX = 240
MAX_THROW_SPEED = 2600.0
THROW_SAMPLE_SECONDS = 0.12         # окно для средней скорости жеста
THROW_KEEP_SECONDS = 0.60           # сколько точек истории держим в памяти
THROW_RELEASE_GRACE = 0.35          # рука может замереть перед отпусканием
THROW_PEAK_WINDOW = 0.030           # окно, по которому оцениваем резкость руки
THROW_PEAK_MIN_SPAN = 0.012         # меньше — это пачка событий, а не движение
MAX_BOUNCES = 3

# Сильный бросок: Арыг улетает за край экрана, а не просто падает.
# Порог не зависит от того, где именно его схватили — бросок из центра
# рабочего стола работает так же, как бросок у края.
STRONG_THROW_SPEED = 1000.0         # px/s — полная скорость в момент отпускания
STRONG_THROW_HORIZONTAL = 340.0     # px/s — без горизонтальной составляющей не улетит
THROW_LIFT_MAX = 1500.0             # потолок стартового подъёма, чтобы дуга не ушла в космос
THROW_LIFT_MIN = 620.0              # даже горизонтальный бросок получает видимую дугу
TOSS_BOUNCE_LIFT = 520.0            # сильный бросок не останавливается об пол
TOSS_BOUNCE_KEEP = 0.85             # сколько горизонтальной скорости остаётся после удара
TOSS_SPIN_MAX = 900.0               # градусов/с — кувырок при сильном броске
TOSS_TRAIL_MAX = 6                  # кадров шлейфа в полёте
THROW_OFFSCREEN_SECONDS = (6.0, 14.0)  # сколько Арыг отсутствует после выброса

# --- Живость --------------------------------------------------------------

WALK_HOP_PX = 4
WALK_HOP_RATE = 9.0
WALK_LEAN_DEG = 2.5
WALK_STEP_DUST_EVERY = 0.28
BREATH_RATE = 2.2
LOOK_AROUND_RANGE = (2.0, 5.0)
STRETCH_INTERVAL = (60.0, 150.0)
STRETCH_SECONDS = 0.8
HEART_COUNT = 5
ANGRY_JITTER_PX = 1

SLEEP_TALK_RANGE = (7.0, 14.0)
SLEEP_TALK_SECONDS = 3.0

PET_BLINK_INTERVAL = 4.2
PET_BLINK_SECONDS = 0.14

# --- Паника при выходе ----------------------------------------------------
# Честный выход: короткая паника, затем процесс действительно завершается.
# Повторный выбор «Выход» завершает сразу, без ожидания.
PANIC_EXIT_SECONDS = 1.4

# --- Меню -----------------------------------------------------------------

MENU_WIDTH = 260
MENU_ROW_H = 36
MENU_PAD = 8
MENU_FONT_SIZE = 16

# --- Пути -----------------------------------------------------------------

# Корень проекта: .../AregaGochi. Собирается от расположения ЭТОГО файла,
# а не от текущей рабочей папки — поэтому одинаков на Windows и Linux.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

ASSETS_DIR = PROJECT_ROOT / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
ARYUG_SPRITES_DIR = SPRITES_DIR / "aryug"
ARYUG_DEFAULT_SPRITE = ARYUG_SPRITES_DIR / "aryg.png"
ARYUG_EXPRESSIONS = {
    name: ARYUG_SPRITES_DIR / f"aryg_{name}.png"
    for name in ("blink", "surprised", "rage", "chew")
}
FONTS_DIR = ASSETS_DIR / "fonts"

DATA_DIR = PROJECT_ROOT / "data"
PHRASES_FILE = DATA_DIR / "phrases.json"

SAVE_FILE_NAME = "aryug_save.json"
SAVE_FORMAT_VERSION = 3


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
    return base / APP_NAME
