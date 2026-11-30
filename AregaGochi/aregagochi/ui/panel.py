"""Панель управления на рабочем столе — чтобы не тыкать правой кнопкой.

Панель выезжает снизу, когда мышь рядом с Арыгом или у нижнего края экрана,
и прячется, когда не нужна (и в первые секунды после запуска — чтобы её заметили).
Кнопки — пиксельные иконки, нарисованные кодом. Полупрозрачности у окна нет
(цветовой ключ), поэтому всё нарисовано чистыми цветами: тёмная плашка,
сливочно-жёлтая рамка, срезанные уголки.
"""

from __future__ import annotations

import pygame

from aregagochi import config
from aregagochi.ui.effects import grid_surface
from aregagochi.ui.text import load_font

BUTTON = 46          # квадрат кнопки
GAP = 6              # промежуток между кнопками
SEP = 6              # ширина разделителя
PAD = 12             # отступ внутри плашки
STAT_H = 22          # высота ряда статов
STAT_CELL = 112      # шаг ячейки стата (подпись + полоска)
STAT_LABEL_W = 34
STAT_BAR_W = 64
STAT_BAR_H = 7
SUB_W, SUB_H = 204, 34   # подменю «Ещё»
CHAMFER = 6

PANEL_BG = (30, 34, 50)
PANEL_BORDER = (240, 204, 92)      # сливочно-жёлтая — в тему масла
BTN_BG = (50, 56, 80)
BTN_BG_HOVER = (84, 92, 126)
BTN_BG_DOWN = (28, 32, 46)
BTN_BORDER = (104, 112, 146)
SEP_COLOR = (70, 76, 100)
TEXT = (242, 242, 238)
TEXT_DIM = (168, 170, 182)
TOOLTIP_BG = (20, 22, 32)
SUB_BG = (36, 40, 58)
SUB_HOVER = (70, 78, 108)
STAT_BG = (22, 24, 34)
STAT_BORDER = (76, 80, 100)
WHITE = (242, 242, 238)

STATS = (("hunger", "еда"), ("mood", "кайф"), ("energy", "бодр"))
STAT_COLORS = {"hunger": (240, 160, 60), "mood": (240, 110, 150), "energy": (100, 170, 250)}

# Порядок кнопок; "|" — разделитель
BUTTONS = ("feed", "play", "sleep", "clean", "wipe", "butter", "|", "smaller", "bigger", "|", "more")
LABELS = {
    "feed": "Покормить",
    "play": "Поиграть",
    "sleep": "Спать / разбудить",
    "clean": "Убрать какашки",
    "wipe": "Вытереть слюну",
    "butter": "Достать масло",
    "smaller": "Арыг меньше",
    "bigger": "Арыг больше",
    "more": "Ещё",
}
SUB_ITEMS = ("reset", "autostart", "exit")
TAB = 30                          # язычок «открыть/закрыть панель» внизу слева
TAB_MARGIN = 14

# --- Пиксельные иконки 12×12 (1 символ = 1 пиксель) -----------------------------

_ICONS = {
    "feed": (
        [
            "............",
            "...dddddd...",
            "..dbbbbbbd..",
            ".dbbbbbbbbd.",
            ".dbbbbbbbbd.",
            "..dbbbbbbd..",
            "...dddddd...",
            "......ww....",
            ".......ww...",
            "......wwww..",
            "............",
            "............",
        ],
        {"b": (198, 120, 58), "d": (142, 84, 38), "w": (246, 240, 228)},
    ),
    "play": (
        [
            "............",
            "..dddddddd..",
            ".dddddddddd.",
            ".ddwwddddrd.",
            "ddwwwwdddrbd",
            "ddwwwwdddddd",
            ".ddwwdddddd.",
            ".dddddddddd.",
            "..dddddddd..",
            "............",
            "............",
            "............",
        ],
        {"d": (62, 66, 84), "w": (232, 232, 238), "r": (236, 88, 88), "b": (96, 164, 244)},
    ),
    "sleep": (
        [
            "............",
            "....yyyy....",
            "...yyyy.....",
            "..yyyy......",
            "..yyyy......",
            "..yyyy......",
            "..yyyy......",
            "..yyyy......",
            "...yyyy.....",
            "....yyyy....",
            "............",
            "............",
        ],
        {"y": (250, 222, 96)},
    ),
    "clean": (
        [
            "..........h.",
            ".........h..",
            "........h...",
            ".......h....",
            "......h.....",
            ".....h......",
            "....bb......",
            "...bbbb.....",
            "..bbbbbb....",
            "..bbbbbb....",
            "...bbbb.....",
            "............",
        ],
        {"h": (160, 110, 56), "b": (236, 206, 128)},
    ),
    "wipe": (
        [
            "............",
            ".....ss.....",
            ".....ss.....",
            ".ssssssssss.",
            "sssssswwssss",
            "sssssswwssss",
            ".ssssssssss.",
            ".....ss.....",
            ".....ss.....",
            "............",
            "............",
            "............",
        ],
        {"s": (150, 222, 242), "w": (255, 255, 255)},
    ),
    "bigger": (
        [
            "............",
            "............",
            ".....ww.....",
            ".....ww.....",
            ".....ww.....",
            ".wwwwwwwwww.",
            ".wwwwwwwwww.",
            ".....ww.....",
            ".....ww.....",
            ".....ww.....",
            "............",
            "............",
        ],
        {"w": WHITE},
    ),
    "smaller": (
        [
            "............",
            "............",
            "............",
            "............",
            "............",
            ".wwwwwwwwww.",
            ".wwwwwwwwww.",
            "............",
            "............",
            "............",
            "............",
            "............",
        ],
        {"w": WHITE},
    ),
    "more": (
        [
            "............",
            "............",
            "............",
            "............",
            "............",
            ".ww..ww..ww.",
            ".ww..ww..ww.",
            "............",
            "............",
            "............",
            "............",
            "............",
        ],
        {"w": WHITE},
    ),
    "butter": (
        [
            "............",
            "............",
            "..tttttttt..",
            ".yyyyyyyyyy.",
            ".yyyyyyyyyy.",
            ".ssssssssss.",
            "............",
            "..pppppppp..",
            ".pppppppppp.",
            "............",
            "............",
            "............",
        ],
        {"t": (255, 240, 160), "y": (250, 205, 70), "s": (210, 160, 40), "p": (228, 228, 222)},
    ),
}


def _chamfered(surface: pygame.Surface, rect: pygame.Rect, fill, border, size: int = CHAMFER) -> None:
    """Плашка со срезанными уголками: угол срезаем чёрным (= прозрачно) и ведём диагональ рамкой."""
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, border, rect, 2)
    corners = (
        ((rect.left, rect.top), (1, 1)),
        ((rect.right - 1, rect.top), (-1, 1)),
        ((rect.left, rect.bottom - 1), (1, -1)),
        ((rect.right - 1, rect.bottom - 1), (-1, -1)),
    )
    for (cx, cy), (sx, sy) in corners:
        pygame.draw.polygon(surface, (0, 0, 0), [(cx, cy), (cx + sx * size, cy), (cx, cy + sy * size)])
        pygame.draw.line(surface, border, (cx + sx * size, cy), (cx, cy + sy * size), 2)


def make_icon(name: str, scale: int) -> pygame.Surface:
    art, palette = _ICONS[name]
    return grid_surface(art, palette, scale)


class ControlPanel:
    """Кнопки под Арыгом. Сам решает, когда показываться, и возвращает id нажатой кнопки."""

    def __init__(self, platform_api=None) -> None:
        self.platform = platform_api
        self.font = load_font(13)
        self.font_small = load_font(12)
        self.show_t = 0.0             # 0 — спрятана, 1 — показана
        self.idle = 0.0               # секунд без причин показывать
        self.first_seconds = config.PANEL_FIRST_SHOW
        self.hover: str | None = None
        self.pressed: str | None = None
        self.sub_open = False
        self.pinned = False             # закреплена язычком: не прячется, пока не щёлкнут снова
        self.rect = pygame.Rect(0, 0, 0, 0)       # плашка с учётом выезда
        self.sub_rect = pygame.Rect(0, 0, 0, 0)
        self.tab_rect = pygame.Rect(0, 0, 0, 0)   # язычок «открыть/закрыть» — виден всегда
        self._btn_rects: list[tuple[str, pygame.Rect]] = []
        self._sub_rects: list[tuple[str, pygame.Rect]] = []
        self._sep_x: list[int] = []
        self.icons = {name: make_icon(name, 3) for name in _ICONS}

    # --- Размеры и раскладка --------------------------------------------------

    @property
    def width(self) -> int:
        n_btn = sum(1 for b in BUTTONS if b != "|")
        n_sep = sum(1 for b in BUTTONS if b == "|")
        return PAD * 2 + n_btn * BUTTON + n_sep * SEP + (len(BUTTONS) - 1) * GAP

    @property
    def height(self) -> int:
        return PAD * 2 + STAT_H + GAP + BUTTON

    @property
    def visible(self) -> bool:
        return self.show_t > 0.02

    def layout(self, screen_size: tuple[int, int], floor_y: float) -> None:
        """Пересчитать прямоугольники под текущее положение (плашка выезжает снизу)."""
        w, _h = screen_size
        full = pygame.Rect(0, 0, self.width, self.height)
        full.midbottom = (w // 2, int(floor_y) - 4)
        full.x = max(4, min(full.x, w - full.width - 4))
        self.full_rect = full
        self.tab_rect = pygame.Rect(TAB_MARGIN, int(floor_y) - TAB - 8, TAB, TAB)
        hidden_dy = int((1.0 - self.show_t) * (self.height + 12))
        self.rect = full.move(0, hidden_dy)

        self._btn_rects = []
        self._sep_x = []
        x = self.rect.x + PAD
        y = self.rect.y + PAD + STAT_H + GAP
        for b in BUTTONS:
            if b == "|":
                self._sep_x.append(x + SEP // 2)
                x += SEP + GAP
                continue
            self._btn_rects.append((b, pygame.Rect(x, y, BUTTON, BUTTON)))
            x += BUTTON + GAP

        self._sub_rects = []
        if self.sub_open:
            sy = self.rect.y - SUB_H * len(SUB_ITEMS) - 6
            sx = self.rect.centerx - SUB_W // 2
            self.sub_rect = pygame.Rect(sx, sy, SUB_W, SUB_H * len(SUB_ITEMS))
            for i, item in enumerate(SUB_ITEMS):
                self._sub_rects.append((item, pygame.Rect(sx, sy + i * SUB_H, SUB_W, SUB_H)))

    # --- Показ/скрытие ----------------------------------------------------------

    def toggle(self) -> bool:
        """Язычок: закрепить (показать и держать) / отпустить. Возвращает новое состояние."""
        self.pinned = not self.pinned
        if self.pinned:
            self.idle = 0.0
        else:
            self.sub_open = False
        return self.pinned

    def update(self, dt: float, reason: bool) -> None:
        if self.first_seconds > 0:
            self.first_seconds -= dt
            reason = True
        if reason or self.sub_open or self.pinned:
            self.idle = 0.0
        else:
            self.idle += dt
        target = 1.0 if (self.pinned or reason or self.sub_open or self.idle < config.PANEL_HIDE_DELAY) else 0.0
        # Двигаемся К цели, а не «туда-обратно»: раньше при show_t == 1.0 шаг считался
        # как на скрытие, панель каждый кадр падала на 13 px и возвращалась — тряска.
        if target > self.show_t:
            self.show_t = min(target, self.show_t + config.PANEL_SHOW_SPEED * dt)
        else:
            self.show_t = max(target, self.show_t - config.PANEL_HIDE_SPEED * dt)
        if self.show_t <= 0.0:
            self.sub_open = False
            self.hover = None

    # --- События ----------------------------------------------------------------

    def hit(self, pos: tuple[int, int]) -> str | None:
        for name, r in self._sub_rects:
            if r.collidepoint(pos):
                return name
        for name, r in self._btn_rects:
            if r.collidepoint(pos):
                return name
        return None

    def handle_event(self, event: pygame.event.Event, screen_size, floor_y) -> tuple[bool, str | None]:
        """Возвращает (событие съедено, id нажатой кнопки или None)."""
        t = event.type
        if t not in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            return False, None
        if t == pygame.MOUSEBUTTONDOWN and event.button != 1:
            return False, None
        if t == pygame.MOUSEBUTTONUP and event.button != 1:
            return False, None
        self.layout(screen_size, floor_y)

        # Язычок работает всегда, даже когда плашка спрятана
        if t == pygame.MOUSEBUTTONDOWN and self.tab_rect.collidepoint(event.pos):
            self.toggle()
            return True, None

        if t == pygame.MOUSEMOTION:
            self.hover = self.hit(event.pos) if self.show_t > 0.3 else None
            return False, None

        if t == pygame.MOUSEBUTTONDOWN:
            if self.show_t < 0.3:
                return False, None
            if self.sub_open:
                if self.sub_rect.collidepoint(event.pos):
                    self.pressed = self.hit(event.pos)
                    return True, None
                self.sub_open = False          # клик мимо — просто закрыли подменю
                return False, None
            name = self.hit(event.pos)
            if name:
                self.pressed = name
                return True, None
            return False, None

        # MOUSEBUTTONUP
        if not self.pressed:
            return False, None
        name, self.pressed = self.pressed, None
        if self.hit(event.pos) != name:
            return True, None                 # увели палец с кнопки — не считаем
        if name == "more":
            self.sub_open = not self.sub_open
            # Сразу пересчитать подменю: раньше прямоугольники пунктов появлялись
            # только на следующем кадре, и первый клик по пункту считался «кликом
            # мимо» и просто закрывал меню.
            self.layout(screen_size, floor_y)
            return True, None
        if name in SUB_ITEMS:
            self.sub_open = False
        return True, name

    # --- Тексты ----------------------------------------------------------------

    def sub_label(self, item: str) -> str:
        if item == "reset":
            return "Новый Арыг"
        if item == "exit":
            return "Выход"
        if item == "autostart":
            on = False
            if self.platform is not None:
                try:
                    on = bool(self.platform.is_autostart())
                except Exception:
                    on = False
            return "С Windows: " + ("вкл" if on else "выкл")
        return item

    def label_for(self, name: str, scale: float) -> str:
        if name in ("bigger", "smaller"):
            return f"{LABELS[name]} (сейчас ×{scale:g})"
        if name in SUB_ITEMS:
            return self.sub_label(name)
        return LABELS.get(name, name)

    # --- Рисование --------------------------------------------------------------

    def draw(self, surface: pygame.Surface, pet, scale: float, screen_size, floor_y: float) -> None:
        if self.show_t <= 0.02:
            self.layout(screen_size, floor_y)
            self._draw_tab(surface)
            return
        self.layout(screen_size, floor_y)
        self._draw_tab(surface)
        r = self.rect
        _chamfered(surface, r, PANEL_BG, PANEL_BORDER)

        # Полоски статов
        total = len(STATS) * STAT_CELL - 16
        sx = r.centerx - total // 2
        for key, label in STATS:
            img = self.font_small.render(label, True, TEXT_DIM)
            surface.blit(img, (sx, r.y + PAD + (STAT_H - img.get_height()) // 2))
            bx, by = sx + STAT_LABEL_W, r.y + PAD + (STAT_H - STAT_BAR_H) // 2
            pygame.draw.rect(surface, STAT_BG, (bx, by, STAT_BAR_W, STAT_BAR_H))
            pygame.draw.rect(surface, STAT_BORDER, (bx, by, STAT_BAR_W, STAT_BAR_H), 1)
            value = max(0.0, min(1.0, float(getattr(pet, key, 0.0)) / 100.0))
            fill_w = int((STAT_BAR_W - 2) * value)
            if fill_w > 0:
                pygame.draw.rect(surface, STAT_COLORS[key], (bx + 1, by + 1, fill_w, STAT_BAR_H - 2))
            sx += STAT_CELL

        # Кнопки
        for name, br in self._btn_rects:
            if name == self.pressed:
                bg = BTN_BG_DOWN
            elif name == self.hover:
                bg = BTN_BG_HOVER
            else:
                bg = BTN_BG
            pygame.draw.rect(surface, bg, br, border_radius=8)
            pygame.draw.rect(surface, BTN_BORDER, br, 1, border_radius=8)
            icon = self.icons[name]
            surface.blit(icon, icon.get_rect(center=br.center))
            if name == "more" and self.sub_open:
                pygame.draw.polygon(
                    surface, PANEL_BORDER,
                    [(br.centerx - 5, br.bottom - 5), (br.centerx + 5, br.bottom - 5), (br.centerx, br.bottom - 10)],
                )
        for x in self._sep_x:
            pygame.draw.rect(surface, SEP_COLOR, (x, r.y + PAD + STAT_H + GAP + 6, 2, BUTTON - 12))

        # Подсказка над кнопкой
        if self.hover and self.show_t > 0.9:
            self._draw_tooltip(surface, self.label_for(self.hover, scale))

        # Подменю «Ещё»
        if self.sub_open:
            _chamfered(surface, self.sub_rect, SUB_BG, PANEL_BORDER, 4)
            for item, sr in self._sub_rects:
                if item == self.hover:
                    pygame.draw.rect(surface, SUB_HOVER, (sr.x + 2, sr.y + 2, sr.w - 4, sr.h - 4), border_radius=4)
                img = self.font.render(self.sub_label(item), True, TEXT)
                surface.blit(img, (sr.x + 14, sr.centery - img.get_height() // 2))

    def _draw_tab(self, surface: pygame.Surface) -> None:
        """Ялычек внизу слева: ≡ — открыть, ▾ — закрыть. Закреплён — жёлтая рамка."""
        tr = self.tab_rect
        _chamfered(surface, tr, PANEL_BG, PANEL_BORDER if self.pinned else BTN_BORDER, 4)
        cx, cy = tr.center
        if self.pinned or self.show_t > 0.5:
            # стрелка вниз («закрыть»)
            pygame.draw.polygon(surface, PANEL_BORDER, [(cx - 6, cy - 3), (cx + 6, cy - 3), (cx, cy + 4)])
        else:
            for i in (-1, 0, 1):
                pygame.draw.rect(surface, TEXT, (cx - 7, cy + i * 5 - 1, 14, 2))

    def _draw_tooltip(self, surface: pygame.Surface, text: str) -> None:
        img = self.font.render(text, True, TEXT)
        w, h = img.get_width() + 14, img.get_height() + 6
        anchor = next((br for n, br in self._btn_rects if n == self.hover), None)
        in_sub = any(n == self.hover for n, _r in self._sub_rects)
        sw, _sh = pygame.display.get_surface().get_size()
        if in_sub and anchor is None:
            anchor = next(br for n, br in self._sub_rects if n == self.hover)
        if anchor is None:
            cx, top = self.rect.centerx, self.rect.top
        else:
            cx, top = anchor.centerx, anchor.top
        x = max(4, min(cx - w // 2, sw - w - 4))
        y = top - h - 6
        if in_sub:
            x = min(anchor.right + 8, sw - w - 4)
            y = anchor.y
        tag = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surface, TOOLTIP_BG, tag, border_radius=4)
        pygame.draw.rect(surface, PANEL_BORDER, tag, 1, border_radius=4)
        surface.blit(img, (tag.x + 7, tag.y + 3))
