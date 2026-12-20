"""Comic props painted inside the pet overlay; no real desktop windows.

Every scene is just drawing: a paper note, a drawn twin, a floor tantrum, a
peek from the edge, a fake "system update" toast, fake desktop files, a screen
glitch and a fake blue screen. Nothing here talks to the OS, creates windows,
touches other processes or writes anywhere.

The "scary" scenes look like malware but are honest jokes: the fake blue screen
closes on any click, the glitch has an OK button, and the files are painted
inside the overlay, not on the real desktop.
"""

from __future__ import annotations

import math
import random

import pygame

from aregagochi.ui.text import load_font, wrap_text


class MischiefStage:
    def __init__(self):
        self.font = load_font(16)
        self.small = load_font(13)
        self.note_rect = pygame.Rect(0, 0, 0, 0)
        self.close_rect = pygame.Rect(0, 0, 0, 0)
        self.update_rect = pygame.Rect(0, 0, 0, 0)
        self.dismiss_rect = pygame.Rect(0, 0, 0, 0)
        self.file_rects: list[pygame.Rect] = []
        self.text = ""
        self._scan_cache: pygame.Surface | None = None
        self._font_cache: dict[int, pygame.font.Font] = {}
        self._intro_fonts: dict[int, pygame.font.Font] = {}

    def _font(self, size: int) -> pygame.font.Font:
        """Шрифты под размер экрана: на 1080p синий экран должен быть крупным."""
        if size not in self._font_cache:
            self._font_cache[size] = load_font(size)
        return self._font_cache[size]

    # --- Общие рисовалки ----------------------------------------------------

    def _label(self, surface, text, center):
        lines = wrap_text(self.small, text, min(225, max(20, surface.get_width() - 30)))
        width = max((self.small.size(line)[0] for line in lines), default=0) + 16
        height = len(lines) * self.small.get_linesize() + 12
        rect = pygame.Rect(0, 0, width, height)
        rect.midbottom = center
        rect.clamp_ip(surface.get_rect().inflate(-8, -8))
        pygame.draw.rect(surface, (255, 236, 165), rect, border_radius=5)
        pygame.draw.rect(surface, (80, 65, 55), rect, 2, border_radius=5)
        for i, line in enumerate(lines):
            surface.blit(
                self.small.render(line, True, (50, 43, 42)),
                (rect.x + 8, rect.y + 6 + i * self.small.get_linesize()),
            )

    # --- Поза персонажа -----------------------------------------------------

    def draw_pet(self, surface, scene) -> bool:
        """Override the pose for a performance; keep physics and hit boxes intact."""
        kind, t = scene.mischief.kind, scene.mischief.elapsed
        image = scene.portrait()
        if image is None or kind not in ("tantrum", "peek"):
            return False
        if kind == "tantrum":
            image = pygame.transform.rotate(image, 80 + math.sin(t * 15) * 14)
            x = scene.x + math.sin(t * 18) * 9
            feet = scene.floor_y() - abs(math.sin(t * 12)) * 18
            scene.stage_rect = image.get_rect(midbottom=(int(x), int(feet)))
            surface.blit(image, scene.stage_rect)
            self._label(
                surface, "Я ОБИДЕЛСЯ. Смотри, как качественно!",
                (int(scene.x), int(feet - image.get_height() - 12)),
            )
        else:
            # A shy entrance from the nearest edge, then a hurried retreat.
            phase = min(1.0, t / 1.2, (6.0 - t) / 1.2)
            left = scene.x < surface.get_width() / 2
            center = -image.get_width() / 2 + phase * image.get_width() * 0.85
            x = center if left else surface.get_width() - center
            image = pygame.transform.rotate(image, -12 if left else 12)
            scene.stage_rect = image.get_rect(midbottom=(int(x), int(scene.floor_y())))
            surface.blit(image, scene.stage_rect)
            self._label(
                surface, "Псс. Ты занят? А теперь? А теперь?",
                (int(x), int(scene.floor_y() - image.get_height() - 8)),
            )
        return True

    # --- Реквизит -----------------------------------------------------------

    def draw_props(self, surface, scene) -> None:
        self.note_rect.size = self.close_rect.size = (0, 0)
        self.update_rect.size = self.dismiss_rect.size = (0, 0)
        self.file_rects = []
        kind, t = scene.mischief.kind, scene.mischief.elapsed
        if kind == "note":
            self._draw_note(surface, scene, t)
        elif kind == "twin":
            self._draw_twin(surface, scene, t)
        elif kind == "update":
            self._draw_update(surface, scene, t)
        elif kind == "files":
            self._draw_files(surface, scene, t)
        elif kind == "glitch":
            self._draw_glitch(surface, scene, t)
        elif kind == "bsod":
            self._draw_bsod(surface, scene, t)
        elif kind == "taskmgr":
            self._draw_taskmgr(surface, scene, t)

    def _draw_note(self, surface, scene, t) -> None:
        width = min(310, surface.get_width() - 16)
        lines = wrap_text(self.font, self.text, width - 30)
        height = 56 + self.font.get_linesize() * len(lines)
        rect = pygame.Rect(0, 0, width, height)
        rect.midbottom = (
            int(scene.x),
            int(scene._pet_rect().top - 18 + math.sin(t * 5) * 3),
        )
        rect.clamp_ip(surface.get_rect().inflate(-12, -12))
        self.note_rect = rect
        pygame.draw.rect(surface, (30, 28, 40), rect.move(4, 5), border_radius=5)
        pygame.draw.rect(surface, (255, 230, 144), rect, border_radius=5)
        pygame.draw.rect(surface, (112, 73, 61), rect, 2, border_radius=5)
        surface.blit(
            self.small.render("ARYG PERSONAL COMPLAINT", True, (76, 49, 54)),
            (rect.x + 12, rect.y + 10),
        )
        self.close_rect = pygame.Rect(rect.right - 28, rect.y + 6, 22, 22)
        self.dismiss_rect = self.close_rect
        pygame.draw.rect(surface, (130, 50, 64), self.close_rect, border_radius=3)
        surface.blit(
            self.small.render("×", True, (255, 245, 230)),
            (self.close_rect.x + 6, self.close_rect.y + 2),
        )
        for i, line in enumerate(lines):
            surface.blit(
                self.font.render(line, True, (60, 40, 40)),
                (rect.x + 14, rect.y + 38 + i * self.font.get_linesize()),
            )

    def _draw_twin(self, surface, scene, t) -> None:
        image = scene.portrait()
        if image is None:
            return
        image = pygame.transform.flip(image, True, False)
        offset = image.get_width() + 25
        x = scene.x + (offset if scene.x < surface.get_width() / 2 else -offset)
        x = max(image.get_width() / 2, min(surface.get_width() - image.get_width() / 2, x))
        y = scene.floor_y() - abs(math.sin(t * 8)) * 12
        surface.blit(image, image.get_rect(midbottom=(int(x), int(y))))
        for index in range(2, 6):
            if t < index * .35:
                break
            cx = (x + index * offset) % max(1, surface.get_width())
            feet = scene.floor_y() - abs(math.sin(t * 7 + index)) * 16
            surface.blit(image, image.get_rect(midbottom=(int(cx), int(feet))))
        self._label(
            surface,
            "Это он начал!" if t < 3.5 else "Я вообще из другого приложения!",
            (int(x), int(y - image.get_height() - 12)),
        )

    def _draw_update(self, surface, scene, t) -> None:
        width = min(330, surface.get_width() - 16)
        height = 150
        rect = pygame.Rect(0, 0, width, height)
        rect.topright = (surface.get_width() - 16, 16)
        rect.clamp_ip(surface.get_rect().inflate(-8, -8))
        self.update_rect = rect
        self.dismiss_rect = rect

        pygame.draw.rect(surface, (18, 20, 26), rect.move(4, 5), border_radius=8)
        pygame.draw.rect(surface, (34, 38, 50), rect, border_radius=8)
        pygame.draw.rect(surface, (150, 160, 185), rect, 2, border_radius=8)

        title = self.small.render("ARYG UPDATE CENTER", True, (235, 238, 245))
        surface.blit(title, (rect.x + 14, rect.y + 12))

        body = "Windows Update: " + (f"{min(99,int(t*35))}%" if t<5.5 else "отменено Арыгом")
        for i, line in enumerate(wrap_text(self.small, body, width - 28)):
            surface.blit(
                self.small.render(line, True, (205, 210, 222)),
                (rect.x + 14, rect.y + 38 + i * self.small.get_linesize()),
            )

        # Полоса прогресса, которая «зависла» — шутка.
        bar = pygame.Rect(rect.x + 14, rect.y + 82, width - 28, 12)
        pygame.draw.rect(surface, (20, 22, 30), bar, border_radius=6)
        progress = min(.99,t*.35) if t<5.5 else 0.
        pygame.draw.rect(
            surface, (120, 200, 140),
            (bar.x, bar.y, int(bar.width * progress), bar.height),
            border_radius=6,
        )

        hint = self.small.render("Click to postpone. Nothing will be installed.", True, (150, 158, 175))
        surface.blit(hint, (rect.x + 14, rect.bottom - 26))

    # --- Фейковые файлы -----------------------------------------------------

    FILE_NAMES = (
        "do_not_open.txt",
        "ARYG_ARCHIVE.zip",
        "definitely_not_virus.exe",
        "maslo.jpg",
    )

    def _draw_files(self, surface, scene, t) -> None:
        """Файлы нарисованы в оверлее — на настоящем рабочем столе их нет."""
        width, height = surface.get_size()
        cell_w = min(184, max(76, width // 4 - 9))
        cell_h = min(126, max(92, (height - 48) // 2))
        cols = 2
        origin_x = width - cols * cell_w - 8 if scene.x <= width/2 else 10
        origin_y = max(42, min(height // 6, height - cell_h - 90))

        # Stagger takeoff, hover, then drop the sheets back in order.
        director = getattr(scene, "director", None)
        span = director.beats[director.index][1] if director and director.kind == "files" else 9
        phase = t / span
        room = min(32, origin_y - 39, cell_h - 90)
        for i, name in enumerate(self.FILE_NAMES):
            col, row = i % cols, i // cols
            wobble = math.sin(t * 3.0 + i * 1.7) * 4
            x = origin_x + col * cell_w + wobble
            lift = min(1, max(0, (phase - i * 0.055) * 5),
                       max(0, (0.88 + i * 0.04 - phase) * 8))
            y = origin_y + row * cell_h - room * lift * (0.8 + 0.2 * math.sin(t * 3 + i))
            icon = self._file_icon(surface, int(x), int(y), name, cell_w - 16)
            self.file_rects.append(icon)

        if self.file_rects:
            union = self.file_rects[0].copy()
            for rect in self.file_rects[1:]:
                union = union.union(rect)
            self.dismiss_rect = union

        title = self.small.render("Бумаги пошли на повышение", True, (245, 245, 245))
        if title.get_width() > 2 * cell_w - 12:
            title = pygame.transform.smoothscale(title, (2 * cell_w - 12, title.get_height()))
        plate = title.get_rect(topleft=(origin_x, max(8, origin_y - 30 - room))).inflate(14, 8)
        pygame.draw.rect(surface, (24, 24, 30), plate, border_radius=6)
        surface.blit(title, (plate.x + 7, plate.y + 4))

    def _file_icon(self, surface, x, y, name, limit) -> pygame.Rect:
        paper = pygame.Rect(x, y, 48, 60)
        pygame.draw.rect(surface, (12, 12, 16), paper.move(3, 4), border_radius=2)
        pygame.draw.rect(surface, (246, 245, 238), paper, border_radius=2)
        pygame.draw.rect(surface, (120, 120, 132), paper, 1, border_radius=2)
        # Загнутый уголок.
        fold = [(paper.right - 16, paper.top), (paper.right, paper.top),
                (paper.right, paper.top + 16)]
        pygame.draw.polygon(surface, (208, 206, 198), fold)
        pygame.draw.line(surface, (120, 120, 132),
                         (paper.right - 16, paper.top), (paper.right - 16, paper.top + 16))
        for i in range(4):
            line = pygame.Rect(paper.x + 8, paper.y + 26 + i * 8, 30 - i * 4, 2)
            pygame.draw.rect(surface, (150, 150, 160), line)

        label = self.small.render(name, True, (250, 250, 250))
        if label.get_width() > limit:
            # Keep the extension legible in compact layouts.
            stem, suffix = name.rsplit(".", 1)
            while stem and self.small.size(stem + "…." + suffix)[0] > limit:
                stem = stem[:-1]
            label = self.small.render(stem + "…." + suffix, True, (250, 250, 250))
        plate = label.get_rect(topleft=(paper.x, paper.bottom + 3)).inflate(6, 4)
        plat = plate.clamp(pygame.Rect(0, 0, surface.get_width(), surface.get_height()))
        pygame.draw.rect(surface, (24, 24, 30), plat, border_radius=4)
        surface.blit(label, (plat.x + 3, plat.y + 2))
        return paper.union(plat)

    # --- Глитч и фейковая ошибка -------------------------------------------

    def _draw_glitch(self, surface, scene, t) -> None:
        width, height = surface.get_size()
        rng = random.Random(int(t * 24))
        palette = ((226, 62, 74), (62, 198, 220), (242, 228, 118),
                   (28, 28, 38), (18, 18, 24))
        for _ in range(16):
            y = rng.randrange(0, max(1, height))
            band_h = rng.randrange(2, max(3, height // 14))
            pygame.draw.rect(
                surface, rng.choice(palette), (0, y, width, band_h),
            )
        self._scanlines(surface)

        rect = pygame.Rect(0, 0, min(420, width - 32), 172)
        rect.center = (width // 2, height // 2)
        pygame.draw.rect(surface, (20, 20, 26), rect.move(5, 6), border_radius=6)
        pygame.draw.rect(surface, (52, 52, 62), rect, border_radius=6)
        pygame.draw.rect(surface, (120, 120, 132), rect, 2, border_radius=6)
        title_bar = pygame.Rect(rect.x, rect.y, rect.width, 28)
        pygame.draw.rect(surface, (34, 34, 44), title_bar,
                         border_top_left_radius=6, border_top_right_radius=6)
        surface.blit(
            self.small.render("Aryg.exe - error", True, (235, 235, 242)),
            (title_bar.x + 10, title_bar.y + 6),
        )

        body = "Could not find the cause. But there definitely is one."
        for i, line in enumerate(wrap_text(self.font, body, rect.width - 28)):
            surface.blit(
                self.font.render(line, True, (220, 220, 230)),
                (rect.x + 14, rect.y + 40 + i * self.font.get_linesize()),
            )
        surface.blit(
            self.small.render("Code: 0x00000042", True, (150, 150, 165)),
            (rect.x + 14, rect.y + 92),
        )

        ok = pygame.Rect(rect.right - 94, rect.bottom - 44, 80, 30)
        pygame.draw.rect(surface, (90, 90, 104), ok, border_radius=4)
        pygame.draw.rect(surface, (170, 170, 185), ok, 1, border_radius=4)
        label = self.font.render("OK", True, (240, 240, 245))
        surface.blit(label, label.get_rect(center=ok.center))
        self.dismiss_rect = ok

    def _scanlines(self, surface) -> None:
        size = surface.get_size()
        if self._scan_cache is None or self._scan_cache.get_size() != size:
            cache = pygame.Surface(size, pygame.SRCALPHA)
            for y in range(0, size[1], 4):
                pygame.draw.line(cache, (0, 0, 0, 70), (0, y), (size[0], y))
            self._scan_cache = cache
        surface.blit(self._scan_cache, (0, 0))

    # --- Фейковый синий экран ----------------------------------------------

    def _intro_font(self, size):
        if size not in self._intro_fonts:
            self._intro_fonts[size] = pygame.font.SysFont("segoeui,liberationsans,dejavusans", size)
        return self._intro_fonts[size]

    def draw_intro(self, surface, progress) -> None:
        """First launch only. Use the whole output, without revealing Aryg yet."""
        width, height = surface.get_size()
        surface.fill((0, 120, 215))
        unit = min(height, width * 1.15)
        face = self._intro_font(max(44, round(unit * .155)))
        body = self._intro_font(max(15, round(unit * .035)))
        small = self._intro_font(max(12, round(unit * .021)))
        x, y = width // 8, height // 7
        white = (255, 255, 255)
        surface.blit(face.render(":(", True, white), (x, y))
        y += face.get_linesize() + round(unit * .04)
        for text in ("На вашем устройстве возникла проблема.", "Мы собираем сведения об ошибке."):
            for line in wrap_text(body, text, width - 2*x):
                surface.blit(body.render(line, True, white), (x, y))
                y += body.get_linesize()
        y += round(unit * .04)
        percent = min(99, int(progress * 100))
        surface.blit(body.render(f"Завершено на {percent}%", True, white), (x, y))
        y += body.get_linesize() + round(unit * .08)
        for text in ("Код остановки: ARYG_JOKE", "Это розыгрыш. Нажмите в любом месте, чтобы продолжить."):
            for line in wrap_text(small, text, width - 2*x):
                surface.blit(small.render(line, True, (220, 240, 255)), (x, y))
                y += small.get_linesize()

    def _draw_bsod(self, surface, scene, t) -> None:
        rect = surface.get_rect()
        surface.fill((0, 120, 215))
        self.dismiss_rect = rect

        height = surface.get_height()
        huge = self._font(max(44, height // 7))
        body = self._font(max(15, height // 32))
        small = self._font(max(11, height // 62))

        pad = max(20, surface.get_width() // 12)
        y = max(24, height // 9)
        surface.blit(huge.render(":(", True, (255, 255, 255)), (pad, y))
        y += huge.get_height() + max(10, height // 60)

        text = ("Your PC ran into a problem. "
                "Aryg is collecting information to tell you about it later.")
        wrap_width = min(surface.get_width() - pad * 2, int(surface.get_width() * 0.62))
        for line in wrap_text(body, text, wrap_width):
            surface.blit(body.render(line, True, (255, 255, 255)), (pad, y))
            y += body.get_linesize()

        duration = scene.mischief.DURATION["bsod"]
        percent = min(99, int(t / duration * 100))
        y += max(8, height // 70)
        surface.blit(
            body.render(f"{percent}% complete", True, (235, 245, 255)),
            (pad, y),
        )

        face=scene.portrait()
        if face is not None:
            surface.blit(face,face.get_rect(bottomright=(rect.right,rect.bottom+int(face.get_height()*.4))))
        surface.blit(body.render("Ой, не та операционка.",True,(255,255,255)),(pad,y+body.get_height()+8))

        note = ("This is not a real crash. Aryg is joking. "
                "Click anywhere to continue.")
        note_y = height - pad - small.get_linesize()
        for line in reversed(wrap_text(small, note, surface.get_width() - pad * 2)):
            surface.blit(small.render(line, True, (225, 240, 255)), (pad, note_y))
            note_y -= small.get_linesize()

        code = small.render("Stop code: ARYG_JOKE", True, (190, 222, 245))
        surface.blit(code, (pad, note_y - small.get_linesize()))

    # --- Фейковый диспетчер задач ------------------------------------------

    # Нарисованный список процессов. Первая строка выглядит как служба Windows,
    # пока не прочитаешь имя до конца. Настоящий диспетчер не открывается.
    TASKMGR_ROWS = (
        ("Windows Service (Aryg)", "0.4 %", "12.3 MB", True),
        ("Explorer", "0.1 %", "48.0 MB", False),
        ("Windows Desktop", "0.0 %", "9.8 MB", False),
        ("maslo.exe", "0.0 %", "0.1 MB", False),
        ("Oil Scheduler", "0.0 %", "82.5 MB", False),
        ("Aryg.exe", "0.3 %", "34.0 MB", False),
    )

    @staticmethod
    def _fit(font: pygame.font.Font, text: str, max_width: int) -> str:
        if font.size(text)[0] <= max_width:
            return text
        while text and font.size(text + "…")[0] > max_width:
            text = text[:-1]
        return text + "…"

    def _draw_taskmgr(self, surface, scene, t) -> None:
        width = min(640, surface.get_width() - 32)
        row_h = 34
        height = min(
            surface.get_height() - 32,
            138 + row_h * len(self.TASKMGR_ROWS),
        )
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (surface.get_width() // 2, surface.get_height() // 2)
        self.dismiss_rect = rect

        pygame.draw.rect(surface, (8, 8, 10), rect.move(6, 8), border_radius=8)
        pygame.draw.rect(surface, (32, 32, 32), rect, border_radius=8)
        pygame.draw.rect(surface, (74, 74, 78), rect, 1, border_radius=8)

        title = pygame.Rect(rect.x, rect.y, rect.width, 38)
        pygame.draw.rect(surface, (43, 43, 43), title,
                         border_top_left_radius=8, border_top_right_radius=8)
        surface.blit(
            self.small.render("Task Manager", True, (238, 238, 238)),
            (title.x + 14, title.y + 11),
        )
        close = pygame.Rect(title.right - 40, title.y + 8, 24, 24)
        pygame.draw.line(surface, (220, 220, 220),
                         (close.x + 6, close.y + 6), (close.right - 6, close.bottom - 6), 2)
        pygame.draw.line(surface, (220, 220, 220),
                         (close.right - 6, close.y + 6), (close.x + 6, close.bottom - 6), 2)

        tabs_y = title.bottom
        surface.blit(
            self.small.render("Processes", True, (245, 245, 245)),
            (rect.x + 18, tabs_y + 9),
        )
        underline = pygame.Rect(rect.x + 12, tabs_y + 28, 84, 3)
        pygame.draw.rect(surface, (0, 120, 215), underline)
        for i, tab in enumerate(("Performance", "Startup")):
            surface.blit(
                self.small.render(tab, True, (165, 165, 170)),
                (rect.x + 112 + i * 160, tabs_y + 9),
            )

        header_y = tabs_y + 42
        name_w = int(width * 0.52)
        cpu_x = rect.x + name_w + 20
        mem_x = rect.x + int(width * 0.78)
        surface.blit(self.small.render("Name", True, (150, 150, 155)),
                     (rect.x + 40, header_y))
        surface.blit(self.small.render("CPU", True, (150, 150, 155)), (cpu_x, header_y))
        surface.blit(self.small.render("Memory", True, (150, 150, 155)), (mem_x, header_y))

        y = header_y + 24
        name_font = self._font(14)
        for i, (name, cpu, mem, current) in enumerate(self.TASKMGR_ROWS):
            if y + row_h > rect.bottom - 24:
                break
            row = pygame.Rect(rect.x + 8, y, rect.width - 16, row_h - 6)
            if current:
                pygame.draw.rect(surface, (38, 79, 120), row, border_radius=4)
            icon = pygame.Rect(row.x + 8, row.y + 8, 18, 18)
            pygame.draw.rect(surface, (0, 120, 215) if current else (90, 90, 96),
                             icon, border_radius=3)
            pygame.draw.rect(surface, (240, 240, 240), icon.inflate(-8, -8), border_radius=2)
            surface.blit(
                name_font.render(
                    self._fit(name_font, name, name_w - 46), True, (238, 238, 238),
                ),
                (row.x + 36, row.y + 8),
            )
            surface.blit(name_font.render(cpu, True, (200, 200, 205)),
                         (cpu_x, row.y + 8))
            surface.blit(name_font.render(mem, True, (200, 200, 205)),
                         (mem_x, row.y + 8))
            y += row_h

        note = self.small.render(
            "Drawn by Aryg. Real processes are untouched.",
            True, (140, 140, 146),
        )
        surface.blit(note, (rect.x + 16, rect.bottom - note.get_height() - 12))
