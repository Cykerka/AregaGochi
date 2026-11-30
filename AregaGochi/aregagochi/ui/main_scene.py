"""Обычный оконный режим (запасной): уютная сцена, Арыг и кнопки.

Нужен на Linux (там нет прозрачного окна) и при запуске с флагом --window.
"""

from __future__ import annotations

import math
import random

import pygame

from aregagochi import config
from aregagochi.core.actions import Action
from aregagochi.core.pet import clamp_stat
from aregagochi.ui import effects
from aregagochi.ui.buttons import ActionButtons
from aregagochi.ui.hud import Hud
from aregagochi.ui.pet_scene import PetScene, SHADOW_COLOR
from aregagochi.ui.text import load_font

FRAME = (23, 43, 43)
WALL = (40, 66, 64)
WALL_LIGHT = (57, 83, 75)
FLOOR = (187, 141, 89)
FLOOR_LINE = (155, 111, 68)
BRASS = (232, 175, 87)
STATUS_INK = (255, 235, 191)
FLOOR_FRACTION = 0.72
STAGE_TOP = 107
CONTROLS_HEIGHT = 79

FLOOR_OFFSET = 40  # насколько ниже линии пола стоят ноги


class MainScene(PetScene):
    """Арыг в окне 480×640: сцена и управление без шкал потребностей."""

    sprite_height = 280

    def __init__(self, save_dir=None) -> None:
        super().__init__(save_dir)
        self.hud = Hud()
        self.buttons = ActionButtons()
        self.button_font = load_font(17)
        self.status_font = load_font(18)
        self.backdrop = self._build_room()
        self.heart = effects.make_heart(3)
        self.petted_at = -1.0
        self.crunch = load_font(20).render("ХРУМ!", True, STATUS_INK)
        self.fart_timer = 0.0
        self.fart_seed = 0
        self.pet_hitbox = pygame.Rect(0, 0, 0, 0)

    def apply_action(self, action: Action) -> str | None:
        if action is Action.BUTTER:
            if self.butter_bites or self.fart_timer:
                return None
            self.start_butter()
            return "butter_start"
        return super().apply_action(action)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.fart_timer = max(0.0, self.fart_timer - dt)
        if self.butter_step(dt) and not self.butter_bites:
            self.fart_seed = random.randrange(1 << 30)
            self.fart_timer = config.BIG_FART_SECONDS
            self.butter_finale()

    def handle_event(self, event) -> None:
        action = self.buttons.handle_event(event, self.pet)
        if action is not None:
            self.apply_action(action)
            return
        # Клик по слюне в окне — вытереть одним движением
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            w, h = config.WINDOW_SIZE
            px, py = event.pos
            for splat in reversed(self.splats.items):
                if STAGE_TOP <= py < h - CONTROLS_HEIGHT and math.hypot(px - splat.x * w, py - max(STAGE_TOP, splat.y * h)) < 50:
                    self.splats.remove(splat)
                    self.say_ambient("wiped")
                    return
            if self.pet_hitbox.collidepoint(event.pos):
                self.comedy.clear()
                if self.pet.sleeping:
                    self.say("sleeping")
                else:
                    self.petted_at = self.anim
                    self.pet.mood = clamp_stat(self.pet.mood + config.PETTED_MOOD)
                    self.say("petted")

    def _handle_core_event(self, event: str) -> None:
        if event == "spit":
            # В окне плюёт в случайное место верхней половины
            self.splats.spawn(y=random.uniform(0.24, 0.60), size=random.uniform(0.8, 1.3) * max(0.5, self.scale))
            self.say_ambient("spit")
            return
        super()._handle_core_event(event)

    @staticmethod
    def _build_room() -> pygame.Surface:
        w, h = config.WINDOW_SIZE
        floor_y = round(h * FLOOR_FRACTION)
        room = pygame.Surface((w, h))
        room.fill(WALL)
        pygame.draw.polygon(room, WALL_LIGHT, [(184, 97), (296, 97), (437, floor_y), (43, floor_y)])
        for x in range(0, w, 24):
            pygame.draw.line(room, (49, 74, 69), (x, 104), (x, floor_y))
        for y in range(130, floor_y, 24):
            pygame.draw.line(room, (49, 74, 69), (0, y), (w, y))

        # Две колонки и светильник обрамляют место, где выступает Арыг.
        for x in (26, w - 80):
            box = pygame.Rect(x, 371, 54, 90)
            pygame.draw.rect(room, FRAME, box.move(3, 3), border_radius=6)
            pygame.draw.rect(room, (69, 91, 81), box, border_radius=6)
            pygame.draw.rect(room, FRAME, box, 2, border_radius=6)
            for y, radius in ((393, 11), (430, 18)):
                pygame.draw.circle(room, FRAME, (box.centerx, y), radius)
                pygame.draw.circle(room, (59, 84, 78), (box.centerx, y), radius - 4)
                pygame.draw.circle(room, (93, 119, 103), (box.centerx, y), 3)

        pygame.draw.rect(room, FLOOR, (0, floor_y, w, h - floor_y))
        pygame.draw.rect(room, FLOOR_LINE, (0, floor_y, w, 5))
        for i, y in enumerate(range(floor_y + 21, h - 80, 24)):
            pygame.draw.line(room, FLOOR_LINE, (0, y), (w, y))
            for x in range(28 + (i % 2) * 55, w, 110):
                pygame.draw.line(room, FLOOR_LINE, (x, y), (x, y + 24))
        pygame.draw.ellipse(room, (140, 87, 64), (103, floor_y + 18, 274, 62))
        pygame.draw.ellipse(room, (210, 151, 93), (111, floor_y + 22, 258, 52), 2)

        pygame.draw.rect(room, FRAME, (0, 0, w, 98))
        pygame.draw.line(room, BRASS, (0, 97), (w, 97), 2)
        pygame.draw.rect(room, FRAME, (w // 2 - 30, 94, 60, 13), border_radius=4)
        pygame.draw.line(room, BRASS, (w // 2 - 20, 105), (w // 2 + 20, 105), 3)
        pygame.draw.rect(room, FRAME, (0, h - CONTROLS_HEIGHT, w, CONTROLS_HEIGHT))
        pygame.draw.line(room, BRASS, (0, h - CONTROLS_HEIGHT), (w, h - CONTROLS_HEIGHT), 2)
        return room

    def draw(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        floor_y = round(h * FLOOR_FRACTION)
        surface.blit(self.backdrop, (0, 0))
        stage = surface.subsurface((0, STAGE_TOP, w, h - CONTROLS_HEIGHT - STAGE_TOP))
        self._draw_mess(stage, w, h)

        anchor = self._draw_aryug(surface, w, h, floor_y)
        butter_pos = (w // 2 + 58, floor_y - 35)
        if self.butter.has_unwrapped:
            butter = effects.make_butter(self.butter_bites, config.BUTTER_BITES)
            surface.blit(butter, butter.get_rect(center=butter_pos))
            if self.chew_timer:
                surface.blit(self.crunch, self.crunch.get_rect(midbottom=(butter_pos[0], butter_pos[1] - 18)))
        if self.fart_timer:
            progress = 1.0 - self.fart_timer / config.BIG_FART_SECONDS
            effects.draw_fart_cloud(stage, (w // 2, floor_y - STAGE_TOP), progress, self.fart_seed)

        since_pet = self.anim - self.petted_at
        if since_pet < 0.7:
            for i, dx in enumerate((-48, 35, 57)):
                heart_x = anchor[0] + dx + round(4 * math.sin(since_pet * 6 + i))
                heart_y = anchor[1] + 45 + 13 * i - round(since_pet * 70)
                surface.blit(self.heart, self.heart.get_rect(center=(heart_x, heart_y)))

        self.hud.draw(surface, self.pet)
        self.buttons.draw(surface, self.button_font, self.pet)
        self.bubble.draw(surface, (anchor[0], max(170, anchor[1])), top_margin=113)
        self.comedy.draw(surface, top=115)
        if self.butter_bites:
            status = self.status_font.render(f"Укусы  {config.BUTTER_BITES - self.butter_bites}/{config.BUTTER_BITES}", True, STATUS_INK)
            badge = status.get_rect(center=(w // 2, h - 100)).inflate(22, 12)
            pygame.draw.rect(surface, FRAME, badge, border_radius=8)
            surface.blit(status, status.get_rect(center=badge.center))

    def _draw_mess(self, stage: pygame.Surface, w: int, h: int) -> None:
        for poop in self.poops.items:
            scale = max(2, min(5, round(3 * poop.size)))
            img = effects.make_poop("fresh" if poop.age < 120 else "old", scale)
            x = round(poop.x * w)
            y = min(stage.get_height(), round(poop.y * h) - STAGE_TOP)
            rect = img.get_rect(midbottom=(x, y))
            stage.blit(img, rect)
            effects.draw_flies(stage, x, rect.top - 9, self.anim + poop.x * 10, rect.width // 2)
        for splat in self.splats.items:
            clean_scale = max(0.5, splat.leftover ** 0.5)
            img = effects.make_splat(splat.seed, splat.size * clean_scale)
            center = (round(splat.x * w), max(0, round(splat.y * h) - STAGE_TOP))
            stage.blit(img, img.get_rect(center=center))

    def _draw_aryug(self, surface: pygame.Surface, w: int, h: int, floor_y: int) -> tuple[int, int]:
        """Рисует Арыга, возвращает точку над головой для облачка."""
        if self.sprite is None:
            feet_y = floor_y + FLOOR_OFFSET
            self.pet_hitbox = pygame.Rect(w // 2 - 72, feet_y - 145, 144, 145)
            return self._draw_shapes(surface, w // 2, feet_y)

        image = self.portrait(startled=self.fart_timer > config.BIG_FART_SECONDS - 0.6)
        bob = round(2 * math.sin(self.anim * 2.5))
        if self.pet.sleeping:
            bed_width = image.get_height() + 40
            effects.draw_bed(surface, w // 2 - bed_width // 2, floor_y + FLOOR_OFFSET, bed_width, effects.BED_ART, pillow_right=False)
            image = pygame.transform.rotate(image, 90)
            rect = image.get_rect(midbottom=(w // 2, floor_y + FLOOR_OFFSET - effects.BED_MATTRESS_H))
            self.pet_hitbox = rect
            surface.blit(image, rect)
            self._draw_zzz(surface, rect.left + 26, rect.top - 13)
            return rect.centerx, rect.top - 8
        if self.chew_timer:
            bob += 6
        elif self.comedy.cue and not self.fart_timer:
            bob -= round(8 * abs(math.sin(self.anim * 9)))
        feet_y = floor_y + FLOOR_OFFSET
        rect = image.get_rect(midbottom=(w // 2, feet_y + bob))

        shadow_w = int(rect.width * 0.7)
        pygame.draw.ellipse(
            surface, SHADOW_COLOR,
            (rect.centerx - shadow_w // 2, feet_y - 10, shadow_w, 18),
        )
        self.pet_hitbox = rect
        surface.blit(image, rect)

        return (rect.centerx, rect.top - 8)

    def _k_range(self) -> tuple[int, int]:
        low, high = super()._k_range()
        if self.sprite_source is None:
            return low, high
        w, h = config.WINDOW_SIZE
        fit = min((w - 24) // self.sprite_source.get_width(), (round(h * FLOOR_FRACTION) - 172) // self.native_height)
        high = max(1, min(fit, high))
        return min(low, high), high
