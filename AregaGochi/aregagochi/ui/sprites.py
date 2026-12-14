"""Спрайты Арыга: убрать фон, обрезать, привести к «нативной» сетке пиксель-арта.

Картинку достаточно сохранить в assets/sprites/aryug/ обычным .png — даже с чёрным
фоном. Правило пиксель-арта: НЕ сглаживать никогда. Поэтому конвейер такой:
  1. фон: цвет фона = самый частый цвет по краям картинки; прозрачными делаются
     только пиксели этого цвета, соединённые с краем (чёрные глаза, обувь и
     контур ВНУТРИ персонажа остаются). Делается маской (быстро, без попиксельного
     Python-цикла): маска «цвет фона» → уменьшаем в 8 раз → заливка от краёв на
     маленькой маске → увеличиваем обратно → пересечение;
  2. размер «пикселя» арта определяется автоматически (длина одноцветных прогонов
     в нескольких строках); по умолчанию 12;
  3. сжатие блоками (BOX = среднее по блоку) ровно в размер пикселя арта →
     «нативный» спрайт, где 1 пиксель арта = 1 пиксель. Альфа приводится к 0/255,
     чтобы не было тёмного ореола от полупрозрачных краёв;
  4. чистый чёрный внутри персонажа поднимается до почти чёрного (чистый чёрный
     на рабочем столе прозрачен — это цветовой ключ окна), силуэт обводится
     контуром в 1 пиксель арта;
  5. на экране нативный спрайт увеличивается ТОЛЬКО в целое число раз (×2, ×3…)
     без сглаживания — пиксели ровные, без ряби и ореола.

Нужен Pillow (`pip install pillow`); без него есть запасной путь на чистом pygame.
"""

from __future__ import annotations

import io
from collections import Counter, deque
from pathlib import Path

import pygame

from aregagochi import config

# Сумма расхождений RGB-каналов, до которой пиксель считается цветом фона
BG_TOLERANCE = 24
# «Почти чёрный»: чистый (0,0,0) прозрачен на рабочем столе (цветовой ключ окна)
NEAR_BLACK = (12, 12, 12)
NEAR_BLACK_LEVEL = 6          # всё, что темнее этого по всем каналам, считается чёрным
DEFAULT_GRID = 12             # размер «пикселя» арта, если определить не удалось
GRID_MIN, GRID_MAX = 4, 32
OUTLINE_WIDTH = 1             # контур, в пикселях арта


def find_image(directory: Path | None = None) -> Path | None:
    """Картинка Арыга: первый по алфавиту .png в папке спрайтов.

    Пока папка пуста — берём последнюю картинку, приложенную к разговору
    (.zwork/attachments внутри проекта). Это удобство на первое время:
    настоящий дом спрайта — assets/sprites/aryug/.
    """
    if directory is not None:
        return _first_png(Path(directory))
    found = _first_png(config.ARYUG_SPRITES_DIR, excluded=tuple(config.ARYUG_EXPRESSIONS.values()))
    if found is not None:
        return found
    try:
        attached = sorted(
            config.PROJECT_ROOT.glob(".zwork/attachments/*/*.png"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return None
    return attached[0] if attached else None


def _first_png(directory: Path, excluded: tuple[Path, ...] = ()) -> Path | None:
    if not directory.is_dir():
        return None
    files = sorted(p for p in directory.glob("*.png") if p not in excluded and not p.name.startswith("."))
    return files[0] if files else None


def load_character(path: Path, target_height: int | None = None) -> pygame.Surface | None:
    """Загрузить персонажа и привести к нативной сетке пиксель-арта.

    Возвращает поверхность, где 1 пиксель = 1 пиксель арта (маленькую!).
    Увеличивать её на экране нужно только в целое число раз (см. pet_scene).
    target_height — если задан, сразу увеличивает в ближайшее целое число раз
    (нужно тестам и оконному запасному пути).

    Никогда не поднимает исключений: если картинку не удалось прочитать — None,
    и игра рисует запасные фигуры.
    """
    path = Path(path)
    surface = None
    try:
        surface = _load_with_pillow(path)
    except ImportError:
        pass  # Pillow нет — идём запасным путём
    except Exception:
        surface = None  # битый файл и т.п. — пробуем запасной путь

    if surface is None:
        try:
            surface = _load_with_pygame(path)
        except Exception:
            return None

    if surface is None or surface.get_width() == 0 or surface.get_height() == 0:
        return None

    if target_height is not None:
        k = max(1, int(target_height / surface.get_height() + 0.5))
        surface = pygame.transform.scale(surface, (surface.get_width() * k, surface.get_height() * k))

    try:
        surface = surface.convert_alpha()
    except pygame.error:
        pass  # окно ещё не создано (тесты) — оставляем поверхность как есть
    return surface


def tinted(surface: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
    """Копия спрайта, умноженная на цвет: лёгкая подкраска под настроение."""
    copy = surface.copy()
    copy.fill((*color, 255), special_flags=pygame.BLEND_RGB_MULT)
    return copy


# --- Путь с Pillow: пиксель-арт без сглаживания ------------------------------


def _resampling():
    from PIL import Image

    return getattr(Image, "Resampling", Image)  # Pillow ≥ 9.1 и старые версии


def _border_color(img) -> tuple:
    """Самый частый цвет по периметру картинки — это цвет фона."""
    w, h = img.size
    border = []
    for x in range(0, w, 2):
        border.append(img.getpixel((x, 0)))
        border.append(img.getpixel((x, h - 1)))
    for y in range(0, h, 2):
        border.append(img.getpixel((0, y)))
        border.append(img.getpixel((w - 1, y)))
    return Counter(border).most_common(1)[0][0]


def _key_out_background(img, background) -> None:
    """Сделать прозрачным фон, соединённый с краями. Чёрное ВНУТРИ персонажа не трогает."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    w, h = img.size
    solid = Image.new("RGB", img.size, tuple(int(v) for v in background[:3]))
    diff = ImageChops.difference(img.convert("RGB"), solid)
    r, g, b = diff.split()
    total = ImageChops.add(ImageChops.add(r, g), b)             # сумма расхождений (клип 255)
    color_mask = total.point(lambda v: 255 if v <= BG_TOLERANCE else 0)   # 255 = цвет фона

    # Связность с краем проверяем на маленькой маске (быстро), потом возвращаем размер.
    # Клетка 6 px: контур арта (~12 px = 2 клетки) после сжатия на клетку непроходим,
    # а зазор между ног (~24 px = 4 клетки) остаётся открытым.
    f = 6
    sw, sh = max(1, w // f), max(1, h // f)
    small = color_mask.resize((sw, sh), _resampling().BOX)
    small = small.point(lambda v: 255 if v >= 128 else 0)
    # Сжимаем проходимую область на клетку: щель шириной в «пиксель» арта (чёрный контур
    # вокруг обуви, наушников) становится непроходимой, и заливка не «протекает» сквозь
    # контур внутрь персонажа. После заливки возвращаем ширину обратно.
    small = small.filter(ImageFilter.MinFilter(3))
    seeds = [(0, 0), (sw - 1, 0), (0, sh - 1), (sw - 1, sh - 1),
             (sw // 2, 0), (sw // 2, sh - 1), (0, sh // 2), (sw - 1, sh // 2)]
    for seed in seeds:
        if small.getpixel(seed) == 255:
            ImageDraw.floodfill(small, seed, 128)
    outside_small = small.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(3))
    outside = outside_small.resize((w, h), _resampling().NEAREST)
    bg_mask = ImageChops.multiply(color_mask, outside)   # и цвет фона, и снаружи

    _r, _g, _b, a = img.split()
    img.putalpha(ImageChops.subtract(a, bg_mask))


def _detect_grid(img, bg) -> int:
    """Размер «пикселя» пиксель-арта: наибольший шаг, которому кратны длины одноцветных прогонов.

    bg — цвет фона (RGB): его прогоны не считаем. Меряем в нескольких строках и колонках.
    Если ничего не получилось — DEFAULT_GRID. Никогда не бросает.
    """
    try:
        from PIL import Image

        rgb = img.convert("RGB")
        bbox = img.split()[3].getbbox()
        if not bbox:
            return DEFAULT_GRID
        x0, y0, x1, y1 = bbox
        runs: list[int] = []
        for frac in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
            y = y0 + int((y1 - y0) * frac)
            runs.extend(_run_lengths(_pixels(rgb.crop((x0, y, x1, y + 1))), bg))
            x = x0 + int((x1 - x0) * frac)
            runs.extend(_run_lengths(_pixels(rgb.crop((x, y0, x + 1, y1))), bg))
        runs = [r for r in runs if r >= GRID_MIN // 2]
        if len(runs) < 8:
            return DEFAULT_GRID

        best, best_score, best_dist = DEFAULT_GRID, 0.0, 10 ** 9
        for g in range(GRID_MIN, GRID_MAX + 1):
            hit = 0
            for r in runs:
                k = max(1, round(r / g))
                if abs(r - k * g) <= 0.15 * g:
                    hit += 1
            score = hit / len(runs)
            if score < 0.75:
                continue
            dist = abs(g - DEFAULT_GRID)
            # Лучший рейтинг; при равных — шаг, ближайший к типичному (12): меньшие шаги
            # всегда «угадывают» (всему кратны), большие — промахиваются по мелким деталям
            if score > best_score + 0.05 or (abs(score - best_score) <= 0.05 and dist < best_dist):
                best, best_score, best_dist = g, score, dist
        return best
    except Exception:
        return DEFAULT_GRID


def _pixels(image):
    if hasattr(image, "get_flattened_data"):
        return image.get_flattened_data()
    return image.getdata()


def _run_lengths(pixels, bg) -> list[int]:
    """Длины прогонов одинакового цвета в одной линии; фон и границы фона не считаем."""
    runs = []
    prev = None
    length = 0
    for px in pixels:
        if px == prev:
            length += 1
            continue
        if prev is not None and prev != bg and length >= 2:
            runs.append(length)
        prev = px
        length = 1
    if prev is not None and prev != bg and length >= 2:
        runs.append(length)
    return runs


def _load_with_pillow(path: Path) -> pygame.Surface | None:
    from PIL import Image

    RS = _resampling()
    img = Image.open(path).convert("RGBA")
    background = _border_color(img)
    has_solid_bg = background[3] != 0 and img.split()[3].getextrema()[0] > 0

    if has_solid_bg:
        _key_out_background(img, background)

    bbox = img.split()[3].getbbox()
    if not bbox:
        return None
    img = img.crop(bbox)
    if img.width < 2 or img.height < 2:
        return None

    grid = _detect_grid(img, tuple(int(v) for v in background[:3]))
    native = img.resize((max(1, img.width // grid), max(1, img.height // grid)), RS.BOX)

    # Альфа только 0 или 255: полупрозрачные края после сжатия дали бы тёмный ореол
    r, g, b, a = native.split()
    native.putalpha(a.point(lambda v: 255 if v >= 128 else 0))
    # Чёрная обувь/наушники соединяются с фоном через чёрный контур — заливка фона
    # «протекает» через него. Закрываем щель в 1 пиксель и возвращаем дыры внутри.
    if has_solid_bg:
        _fill_enclosed_holes(native)
    # Прозрачным пикселям — чистый чёрный RGB: на рабочем столе прозрачность идёт
    # по цвету (цветовой ключ окна), а не по альфе
    alpha = native.split()[3]
    black = Image.new("RGB", native.size, (0, 0, 0))
    black.paste(native.convert("RGB"), (0, 0), alpha)
    native = black.convert("RGBA")
    native.putalpha(alpha)

    native = _lift_black_pil(native)
    if has_solid_bg:
        native = _restore_outline_pil(native, background)

    buffer = io.BytesIO()
    native.save(buffer, format="PNG")
    buffer.seek(0)
    return pygame.image.load(buffer)


def _fill_enclosed_holes(img) -> None:
    """Вернуть прозрачные «дыры», соединённые с фоном только через щель в 1 пиксель.

    Дилатация непрозрачного на 1 пиксель закрывает щель (съеденный контур), после
    чего заливкой от краёв находим всё, что действительно снаружи; остальное — дыра
    (обувь, наушники) — и делаем её снова непрозрачной. Цвета не трогали, только альфу.
    """
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    alpha = img.split()[3]
    w, h = img.size
    if w < 4 or h < 4:
        return
    dilated = alpha.filter(ImageFilter.MaxFilter(3))
    open_area = dilated.point(lambda v: 255 if v == 0 else 0)   # 255 = прозрачное в расширенной маске
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    for seed in seeds:
        if open_area.getpixel(seed) == 255:
            ImageDraw.floodfill(open_area, seed, 128)
    outside = open_area.point(lambda v: 255 if v == 128 else 0)
    transparent = alpha.point(lambda v: 255 if v == 0 else 0)
    holes = ImageChops.subtract(transparent, outside)
    if holes.getbbox() is None:
        return
    img.putalpha(ImageChops.add(alpha, holes))


def _restore_outline_pil(img, background):
    """Обвести силуэт контуром в 1 пиксель арта.

    Ключевание съедает внешний чёрный контур персонажа (он того же цвета, что и фон,
    и соединён с ним). Цвет контура — как у фона, если фон не тёмный; иначе почти
    чёрный (чистый чёрный прозрачен на рабочем столе).
    """
    from PIL import Image, ImageChops, ImageFilter, ImageOps

    img = ImageOps.expand(img, border=OUTLINE_WIDTH, fill=(0, 0, 0, 0))
    alpha = img.split()[3]
    dilated = alpha.filter(ImageFilter.MaxFilter(OUTLINE_WIDTH * 2 + 1))
    ring = ImageChops.subtract(dilated, alpha)  # кайма вокруг непрозрачного
    if max(background[0], background[1], background[2]) > 24:
        color = (background[0], background[1], background[2], 255)
    else:
        color = (*NEAR_BLACK, 255)
    img.paste(color, (0, 0), ring)
    return img


def _lift_black_pil(img):
    """Все непрозрачные почти-чёрные пиксели сделать (12,12,12): чистый чёрный прозрачен на столе."""
    from PIL import ImageChops

    r, g, b, a = img.split()
    darkest = ImageChops.lighter(ImageChops.lighter(r, g), b)  # максимум каналов
    black = darkest.point(lambda v: 255 if v <= NEAR_BLACK_LEVEL else 0)
    visible = a.point(lambda v: 255 if v > 0 else 0)
    mask = ImageChops.multiply(black, visible)
    img.paste((*NEAR_BLACK, 255), (0, 0), mask)
    return img


# --- Запасной путь на чистом pygame (медленнее, без определения сетки) --------


def _load_with_pygame(path: Path) -> pygame.Surface | None:
    surface = _ensure_alpha(pygame.image.load(str(path)))
    if surface.get_height() > 512:
        surface = _fit_height(surface, 512)       # без сглаживания: пиксель-арт не мылим
    surface = _flood_fill_borders(surface)
    surface = _crop_pygame(surface)
    return _lift_black_pygame(surface)


def _lift_black_pygame(surface: pygame.Surface) -> pygame.Surface:
    """То же, что _lift_black_pil, но на pygame (медленно, зато без Pillow)."""
    w, h = surface.get_size()
    near = (*NEAR_BLACK, 255)
    for y in range(h):
        for x in range(w):
            c = surface.get_at((x, y))
            if c.a and max(c.r, c.g, c.b) <= NEAR_BLACK_LEVEL:
                surface.set_at((x, y), near)
    return surface


def _ensure_alpha(surface: pygame.Surface) -> pygame.Surface:
    """Поверхность с настоящим альфа-каналом — иначе set_at(alpha=0) не работает."""
    if surface.get_bitsize() == 32 and surface.get_flags() & pygame.SRCALPHA:
        return surface
    try:
        return surface.convert_alpha()
    except pygame.error:  # окно ещё не создано
        rgba = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        rgba.blit(surface, (0, 0))
        return rgba


def _is_background(color, background) -> bool:
    return (abs(color.r - background.r) + abs(color.g - background.g)
            + abs(color.b - background.b)) <= BG_TOLERANCE


def _flood_fill_borders(surface: pygame.Surface) -> pygame.Surface:
    """Сделать прозрачным фон, соединённый с краями картинки (BFS от всех краёв)."""
    w, h = surface.get_size()
    background = surface.get_at((0, 0))
    if background.a == 0:
        return surface

    visited = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))

    while queue:
        x, y = queue.popleft()
        index = y * w + x
        if visited[index]:
            continue
        visited[index] = 1
        color = surface.get_at((x, y))
        if color.a == 0 or not _is_background(color, background):
            continue
        surface.set_at((x, y), (0, 0, 0, 0))
        if x > 0:
            queue.append((x - 1, y))
        if x + 1 < w:
            queue.append((x + 1, y))
        if y > 0:
            queue.append((x, y - 1))
        if y + 1 < h:
            queue.append((x, y + 1))
    return surface


def _crop_pygame(surface: pygame.Surface) -> pygame.Surface:
    mask = pygame.mask.from_surface(surface, threshold=1)
    rects = mask.get_bounding_rects()
    if not rects:
        return surface
    box = rects[0]
    for other in rects[1:]:
        box = box.union(other)
    return surface.subsurface(box).copy()


def _fit_height(surface: pygame.Surface, target_height: int) -> pygame.Surface:
    if surface.get_height() == target_height:
        return surface
    width = max(1, round(surface.get_width() * target_height / surface.get_height()))
    return pygame.transform.scale(surface, (width, target_height))
