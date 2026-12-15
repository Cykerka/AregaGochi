"""Local weather, a collapsing stack and a miscalibrated magnifier."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.acrobats import arc, pulse, stars
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, burst, ease


def gust(dst, x, y, h, t, power, front):
    # The two halves of each spiral pass behind and in front of the performer.
    k = max(1, round(h / 74))
    for i in range(6):
        cy = y - h * (0.11 + i * 0.22)
        r = power * h * (0.27 + 0.11 * i)
        cx = x + 0.07 * h * sin(t * 5 + i)
        start = t * 7 + i * 1.8
        path = []
        for j in range(26):
            a = start + j * 0.18
            if (sin(a) > 0) == front:
                path.append((cx + r * cos(a), cy + r * 0.16 * sin(a) - h * j * 0.003))
            else:
                if len(path) > 1:
                    pygame.draw.lines(dst, LIGHT if front else SHADE, False, path, k)
                path = []
        if len(path) > 1:
            pygame.draw.lines(dst, LIGHT if front else SHADE, False, path, k)
        if front and i % 2:
            angle = start * 0.66
            px, py = cx + r * cos(angle), cy + h * 0.1 * sin(angle)
            paper = [
                (px + h * 0.102 * power * cos(angle + a), py + h * 0.102 * power * sin(angle + a))
                for a in (0, 1, pi, pi + 1)
            ]
            pygame.draw.polygon(dst, (GOLD, MINT, RED)[i // 2], paper)
            pygame.draw.lines(dst, INK, True, paper, k)


def brick(dst, x, y, h, angle, odd):
    k = max(1, round(h / 52))
    block = pygame.Surface((max(2, round(0.51 * h)), max(2, round(0.22 * h))), pygame.SRCALPHA)
    rect = block.get_rect()
    pygame.draw.rect(block, INK, rect, border_radius=k)
    pygame.draw.rect(
        block, "#bd544e" if odd else "#d8844b", rect.inflate(-2 * k, -2 * k), border_radius=k
    )
    pygame.draw.line(block, "#ffd183", (k * 2, k * 2), (rect.right - k * 3, k * 2), k)
    tile = pygame.transform.rotate(block, angle)
    dst.blit(tile, tile.get_rect(center=(round(x), round(y))))


def lens(dst, cx, cy, h, side, *, handle_down=False):
    direction = 1 if handle_down else -1
    k = max(1, round(h / 52))
    for color, width in [(INK, 9), ("#9b5939", 5)]:
        pygame.draw.line(
            dst,
            color,
            (cx + side * 0.36 * h, cy + direction * 0.36 * h),
            (cx + side * 0.67 * h, cy + direction * 0.65 * h),
            width * k,
        )
    for color, r in [(INK, 0.56), (MINT, 0.54), (INK, 0.49)]:
        pygame.draw.circle(dst, color, (cx, cy), round(r * h), max(1, round(h * 0.028)))
    pygame.draw.arc(dst, LIGHT, (cx - 0.45 * h, cy - 0.45 * h, 0.9 * h, 0.9 * h), 1.93, 2.75, k * 2)


def draw(dst, scene, d, n, home):
    w, height = dst.get_size()
    h = min(scene.current_height(), w * 0.205, height * 0.32)
    x, floor = scene.x, scene.y
    y = floor
    side = scene.facing
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    outfit = d.settings["costume"] if d.settings["costume"] != "auto" else d.costume
    scale = h / scene.current_height()
    face = None
    stride = sin(scene.anim * 14) if enter < 1 or leave else 0
    angle = scene.spin
    if n == 58:
        power = ease(line, 0, 0.39) * (1 - ease(reply, 0, 0.26))
        launch = arc(ease(pause))
        x += (
            side
            * h
            * (0.33 * sin(line * 4 * pi) * power + 1.34 * ease(pause) * (1 - ease(reply, 0.46, 0.93)))
        )
        y -= h * (0.39 * power + 0.67 * launch)
        angle += side * (720 * ease(line, 0.14, 1) + 360 * ease(pause))
        if power:
            face = "surprised"
            gust(dst, x, floor, h, scene.anim, power, False)
        if 0.46 < reply < 0.93:
            stride = sin(scene.anim * 14)
        burst(dst, x, floor, h, ease(reply, 0.24, 0.39))
    elif n == 59:
        rumble = ease(line, 0.27, 0.72) * (1 - ease(pause, 0.48, 0.95))
        wave = sin(scene.anim * 32)
        x += wave * 0.055 * h * rumble
        y -= abs(wave) * 0.055 * h * rumble
        angle += side * (rumble * 6 * wave + 22 * pulse(pause, 0.56, 1))
        face = "surprised" if rumble > 0.28 else "rage" if 0.02 < reply < 0.32 else None
        for i in range(5):
            fall = ease(pause + i * 0.1, 0.40, 0.99)
            # Upper blocks begin tipping first, then fan out away from the actor.
            xx = home + side * h * (1.16 + fall * (i - 1) * 0.52) + wave * h * 0.052 * rumble * (i + 1)
            yy = floor - h * (
                0.115
                + 1.2 * (1 - ease(enter) + ease(leave))
                + 0.225 * i * (1 - fall)
                + 0.13 * arc(fall)
            )
            brick(dst, xx, yy, h, round(side * (wave * rumble * i * 4 + 180 * (i % 2) * fall)), i % 2)
        burst(dst, home + side * h * 1.46, floor, h, ease(reply, 0, 0.13))
    else:
        swell = ease(line, 0.12, 0.96)
        shrink = ease(pause, 0.1, 0.97)
        restore = ease(reply, 0.5, 0.82)
        scale *= 1 + 1.03 * swell - 1.66 * shrink + 0.63 * restore
        if shrink and restore < 1:
            face = "surprised"
        angle += side * 12 * pulse(reply, 0.68, 0.91)
    hit = draw_actor(
        dst,
        scene,
        x,
        y,
        scale=scale,
        facing=-side if leave or n == 58 and reply > 0.45 else side,
        angle=angle,
        expression=face,
        stride=stride,
        outfit=outfit,
        nod=sin(scene.anim * 3),
        support="floor",
    )
    if n == 58:
        if power:
            gust(dst, x, floor, h, scene.anim, power, True)
        elif 0.26 < reply < 0.45:
            stars(dst, hit, h, scene.anim)
    elif n == 60:
        reveal = ease(reply, 0, 0.22) * (1 - ease(reply, 0.55, 0.77))
        if reveal:
            lens(dst, x + side * h * 1.5 * (1 - reveal), floor - 0.39 * h, h * 0.65, side)
    return hit.centerx, round(
        min(hit.top - 0.05 * h, floor - h * (2.22 if n == 60 and not reply else 1.59))
    )
