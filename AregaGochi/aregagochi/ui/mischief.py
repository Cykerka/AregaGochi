"""Comic props painted inside the pet overlay; no real desktop windows."""

import math

import pygame

from aregagochi.ui.text import load_font, wrap_text


class MischiefStage:
    def __init__(self):
        self.font = load_font(16)
        self.small = load_font(13)
        self.note_rect = pygame.Rect(0, 0, 0, 0)
        self.close_rect = pygame.Rect(0, 0, 0, 0)
        self.text = ""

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
            surface.blit(self.small.render(line, True, (50, 43, 42)),
                         (rect.x + 8, rect.y + 6 + i * self.small.get_linesize()))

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
            self._label(surface, "Я ОБИДЕЛСЯ. Смотри, как качественно!",
                        (int(scene.x), int(feet - image.get_height() - 12)))
        else:
            # A shy entrance from the nearest edge, then a hurried retreat.
            phase = min(1.0, t / 1.2, (6.0 - t) / 1.2)
            left = scene.x < surface.get_width() / 2
            center = -image.get_width() / 2 + phase * image.get_width() * 0.85
            x = center if left else surface.get_width() - center
            image = pygame.transform.rotate(image, -12 if left else 12)
            surface.blit(image, image.get_rect(midbottom=(int(x), int(scene.floor_y()))))
            self._label(surface, "Псс. Ты занят? А теперь? А теперь?",
                        (int(x), int(scene.floor_y() - image.get_height() - 8)))
        return True

    def draw_props(self, surface, scene):
        self.note_rect.size = self.close_rect.size = (0, 0)
        kind, t = scene.mischief.kind, scene.mischief.elapsed
        if kind == "note":
            width = min(310, surface.get_width() - 16)
            lines = wrap_text(self.font, self.text, width - 30)
            height = 56 + self.font.get_linesize() * len(lines)
            rect = pygame.Rect(0, 0, width, height)
            rect.midbottom = (int(scene.x), int(scene._pet_rect().top - 18 + math.sin(t * 5) * 3))
            rect.clamp_ip(surface.get_rect().inflate(-12, -12))
            self.note_rect = rect
            pygame.draw.rect(surface, (30, 28, 40), rect.move(4, 5), border_radius=5)
            pygame.draw.rect(surface, (255, 230, 144), rect, border_radius=5)
            pygame.draw.rect(surface, (112, 73, 61), rect, 2, border_radius=5)
            surface.blit(self.small.render("ЛИЧНАЯ ЖАЛОБА АРЫГА", True, (76, 49, 54)), (rect.x + 12, rect.y + 10))
            self.close_rect = pygame.Rect(rect.right - 28, rect.y + 6, 22, 22)
            pygame.draw.rect(surface, (130, 50, 64), self.close_rect, border_radius=3)
            surface.blit(self.small.render("×", True, (255, 245, 230)), (self.close_rect.x + 6, self.close_rect.y + 2))
            for i, line in enumerate(lines):
                surface.blit(self.font.render(line, True, (60, 40, 40)),
                             (rect.x + 14, rect.y + 38 + i * self.font.get_linesize()))
        elif kind == "twin":
            image = scene.portrait()
            if image is None:
                return
            image = pygame.transform.flip(image, True, False)
            offset = image.get_width() + 25
            x = scene.x + (offset if scene.x < surface.get_width() / 2 else -offset)
            x = max(image.get_width() / 2, min(surface.get_width() - image.get_width() / 2, x))
            y = scene.floor_y() - abs(math.sin(t * 8)) * 12
            surface.blit(image, image.get_rect(midbottom=(int(x), int(y))))
            self._label(surface, "Это он начал!" if t < 3.5 else "Я вообще из другого приложения!",
                        (int(x), int(y - image.get_height() - 12)))
