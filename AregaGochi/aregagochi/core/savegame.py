"""Сохранение и загрузка Арыга.

Формат — JSON: статы из pet.Aryug + какашки + слюны + масштаб + метка времени.
Папка — из config.get_save_dir(), своя для Windows и Linux.

Кроссплатформенные детали:
  * open(..., encoding="utf-8") — ОБЯЗАТЕЛЬНО, без него Windows возьмёт cp1251;
  * ensure_ascii=False — иначе русские фразы в сейве станут \\uXXXX-кашей;
  * атомарная запись: сначала во временный файл, потом os.replace() —
    если игра вырубится посреди сохранения, старый сейв не побьётся.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from aregagochi import config
from aregagochi.core.pet import Aryug
from aregagochi.core.poop import PoopManager
from aregagochi.core.splats import SplatManager

FORMAT_VERSION = 2


def _save_path(save_dir: Path | None = None) -> Path:
    folder = Path(save_dir) if save_dir else config.get_save_dir()
    return folder / config.SAVE_FILE_NAME


def save(pet: Aryug, poops: PoopManager, save_dir: Path | None = None,
         splats: SplatManager | None = None, scale: float | None = None) -> Path:
    """Сохранить Арыга, какашки, слюны и масштаб. Возвращает путь к файлу."""
    path = _save_path(save_dir)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "version": FORMAT_VERSION,
        "saved_at": time.time(),
        "pet": pet.to_dict(),
        "poops": poops.to_dict(),
        "splats": splats.to_dict() if splats is not None else [],
        "scale": float(scale) if scale else 1.0,
    }
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return path


def load_full(save_dir: Path | None = None) -> dict | None:
    """Загрузить всё: pet, poops, splats, scale. None — сейва нет или он битый."""
    path = _save_path(save_dir)
    if not path.is_file():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {
            "pet": Aryug.from_dict(data["pet"]),
            "poops": PoopManager.from_dict(data.get("poops", [])),
            "splats": SplatManager.from_dict(data.get("splats", [])),
            "scale": float(data.get("scale") or 1.0),
        }
    except (OSError, ValueError, KeyError, TypeError):
        return None


def load(save_dir: Path | None = None) -> tuple[Aryug, PoopManager] | None:
    """Только Арыг и какашки (старый интерфейс, нужен тестам)."""
    data = load_full(save_dir)
    if data is None:
        return None
    return data["pet"], data["poops"]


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
