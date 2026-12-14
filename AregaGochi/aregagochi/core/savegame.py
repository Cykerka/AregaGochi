"""Сохранение и загрузка Арыга.

Формат — JSON: настроение, возраст, сон и масштаб. Папка — из
config.get_save_dir(), своя для Windows и Linux.

Кроссплатформенные детали:
  * open(..., encoding="utf-8") — ОБЯЗАТЕЛЬНО, без него Windows возьмёт cp1251;
  * ensure_ascii=False — иначе русские фразы в сейве станут \\uXXXX-кашей;
  * атомарная запись: сначала во временный файл, потом os.replace() —
    если игра вырубится посреди сохранения, старый сейв не побьётся.
"""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

from aregagochi import config
from aregagochi.core.pet import Aryug


def _save_path(save_dir: Path | None = None) -> Path:
    folder = Path(save_dir) if save_dir else config.get_save_dir()
    return folder / config.SAVE_FILE_NAME


def save(pet: Aryug, save_dir: Path | None = None, scale: float | None = None, intensity: str = "обычный") -> Path:
    """Сохранить Арыга и масштаб. Возвращает путь к файлу."""
    path = _save_path(save_dir)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "version": config.SAVE_FORMAT_VERSION,
        "saved_at": time.time(),
        "intensity": intensity,
        "pet": pet.to_dict(),
        "scale": float(scale) if scale else 1.0,
    }
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return path


def load_full(save_dir: Path | None = None) -> dict | None:
    """Загрузить состояние. None — сейва нет или он битый."""
    path = _save_path(save_dir)
    if not path.is_file():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("pet", {}), dict):
            return None
        if not math.isfinite(float(data.get("scale") or 1.)):
            return None
        return {
            "intensity": data.get("intensity", "обычный"),
            "pet": Aryug.from_dict(data.get("pet")),
            "scale": float(data.get("scale") or 1.0),
        }
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return None


def reset(save_dir: Path | None = None) -> bool:
    """Удалить сейв («Новый Арыг»). True, если файла больше нет."""
    path = _save_path(save_dir)
    try:
        path.unlink()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return not path.exists()
