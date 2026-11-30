"""Comic props painted inside the pet overlay; no real desktop windows.

Every scene is just drawing: a paper note, a drawn twin, a floor tantrum, a
peek from the edge and a fake "system update" toast. Nothing here talks to the
OS, creates windows or touches other processes.
"""

from __future__ import annotations

import math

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
        self.text = ""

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
            surface.blit(image, image.get_rect(midbottom=(int(x), int(feet))))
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
            surface.blit(image, image.get_rect(midbottom=(int(x), int(scene.floor_y()))))
            self._label(
                surface, "Псс. Ты занят? А теперь? А теперь?",
                (int(x), int(scene.floor_y() - image.get_height() - 8)),
            )
        return True

    # --- Реквизит -----------------------------------------------------------

    def draw_props(self, surface, scene) -> None:
        self.note_rect.size = self.close_rect.size = (0, 0)
        self.update_rect.size = self.dismiss_rect.size = (0, 0)
        kind, t = scene.mischief.kind, scene.mischief.elapsed
        if kind == "note":
            self._draw_note(surface, scene, t)
        elif kind == "twin":
            self._draw_twin(surface, scene, t)
        elif kind == "update":
            self._draw_update(surface, scene, t)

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
            self.small.render("ЛИЧНАЯ ЖАЛОБА АРЫГА", True, (76, 49, 54)),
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

        title = self.small.render("ЦЕНТР ОБНОВЛЕНИЙ АРЫГА", True, (235, 238, 245))
        surface.blit(title, (rect.x + 14, rect.y + 12))

        body = "Доступно важное обновление: «Масло 82,5%»."
        for i, line in enumerate(wrap_text(self.small, body, width - 28)):
            surface.blit(
                self.small.render(line, True, (205, 210, 222)),
                (rect.x + 14, rect.y + 38 + i * self.small.get_linesize()),
            )

        # Полоса прогресса, которая «зависла» — шутка.
        bar = pygame.Rect(rect.x + 14, rect.y + 82, width - 28, 12)
        pygame.draw.rect(surface, (20, 22, 30), bar, border_radius=6)
        progress = 0.35 + 0.1 * abs(math.sin(t * 2.5))
        pygame.draw.rect(
            surface, (120, 200, 140),
            (bar.x, bar.y, int(bar.width * progress), bar.height),
            border_radius=6,
        )

        hint = self.small.render("Нажми, чтобы отложить. Ничего не обновится.", True, (150, 158, 175))
        surface.blit(hint, (rect.x + 14, rect.bottom - 26))
