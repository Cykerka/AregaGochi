"""A tiny jury grades the host when screen sharing starts."""

from math import pi, sin

import pygame

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, ease


def card(dst, x, y, h, wrong):
    # A symmetric zero and a single bar still read when the paddle is upside down.
    front = pygame.Surface((32, 23), pygame.SRCALPHA)
    pygame.draw.rect(front, INK, (0, 0, 32, 23), border_radius=4)
    pygame.draw.rect(front, LIGHT, (2, 2, 28, 19), border_radius=3)
    pygame.draw.rect(front, RED, (7, 5, 4, 13))
    pygame.draw.rect(front, RED, (15, 5, 10, 13), 3, 2)
    img = pygame.transform.scale(front, (max(1, round(h * 0.44)), max(1, round(h * 0.32))))
    img = pygame.transform.rotate(img, round(180 * wrong))
    dst.blit(img, img.get_rect(center=(round(x), round(y))))


def draw(dst, scene, d, _number, home):
    side = scene.facing
    x, y = scene.x, scene.y
    h = min(scene.current_height(), dst.get_height() * 0.46, dst.get_width() * 0.23)
    scale = h / scene.current_height()
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    turn = ease(reply, 0.39, 0.49)
    reveal = ease(line, 0.28, 0.58)
    k = max(1, round(h / 52))
    for j in range(2):
        # Two seats are reserved even when the user disables clones.
        step = ease(enter, 0.22 * j, 0.78 + 0.22 * j) * (1 - ease(leave, 0, 0.68 + j * 0.23))
        seat = home + side * h * (0.87 + j * 0.66)
        floor = y + h * (1 - step)
        up = ease(line, 0.23 + j * 0.18, 0.36 + j * 0.18)
        wobble = sin(pi * ease(reply, 0.34, 0.53)) if j else 0
        if j < d.settings["clones"]:
            draw_actor(
                dst,
                scene,
                seat,
                floor,
                clone=True,
                facing=-side,
                scale=scale * 0.49,
                outfit="glasses" if j else "robe",
                nod=sin(scene.anim * 3 + j),
                expression="surprised" if wobble > 0.3 else None,
            )
        else:
            pygame.draw.rect(
                dst, SHADE, (seat - 0.19 * h, floor - 0.28 * h, 0.38 * h, 0.28 * h), border_radius=4 * k
            )
        pole = seat + side * 0.19 * h
        py = floor - h * (0.36 + 0.47 * up + 0.13 * wobble)
        if up:
            pygame.draw.line(dst, INK, (pole, floor - 0.17 * h), (pole, py), k * 3)
            pygame.draw.line(dst, GOLD, (pole, floor - 0.17 * h), (pole, py), k)
            card(dst, pole, py, h * up, (1 - turn) * j)
    if turn:
        for i in range(18):
            t = ease(reply, 0.48 + (i % 3) * 0.035, 0.81 + (i % 5) * 0.04)
            if 0 < t < 1:
                cx = home + side * h * (0.7 + (i % 7) * 0.16 + 0.17 * sin(i + 12 * t))
                cy = y - h * (0.72 + (i % 5) * 0.51 * 4 * t * (1 - t) - 0.72 * t)
                pygame.draw.rect(dst, (RED, MINT, GOLD)[i % 3], (cx, cy, 2 * k, 3 * k))
    lean = side * (13 * reveal * (1 - turn) - 17 * sin(pi * ease(reply, 0.56, 0.79)))
    face = "rage" if pause and turn < 0.7 else "surprised" if line > 0.6 and not turn else None
    outfit = d.settings["costume"] if d.settings["costume"] != "auto" else "tie"
    hit = draw_actor(
        dst,
        scene,
        x,
        y,
        scale=scale,
        outfit=outfit,
        facing=-side if leave else side,
        expression=face,
        angle=lean + scene.spin,
        stride=sin(scene.anim * 14) if enter < 1 or leave else 0,
        support="floor",
        nod=sin(scene.anim * 3),
    )
    # Keep the microphone in the moving hand.
    hand = (x + side * 0.31 * h, y - 0.33 * h)
    tip = (x + side * 0.29 * h, y - 0.52 * h)
    pygame.draw.line(dst, INK, hand, tip, 4 * k)
    pygame.draw.circle(dst, INK, tip, 5 * k)
    pygame.draw.circle(dst, SHADE, tip, 4 * k)
    pygame.draw.circle(dst, LIGHT, (tip[0] - k, tip[1] - k), k)
    pygame.draw.circle(dst, INK, hand, 4 * k)
    pygame.draw.circle(dst, "#ffc28d", hand, 3 * k)
    return hit.centerx, round(min(hit.top, y - 1.32 * h))
