"""Floor acts. The director controls pacing, the pose controls contact with the set."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, burst, ease

NUMBERS = {41, 42, 43, 44, 49}


def arc(t):
    return 4 * t * (1 - t)


def pulse(t, a, b):
    return sin(pi * ease(t, a, b)) if a < t < b else 0.0


def peel(dst, x, y, h, angle):
    # Three splayed lobes, stalk and brown tips, rotating as one.
    k = h / 52
    c, s = cos(angle), sin(angle)

    def at(u, v):
        return round(x + k * (u * c - v * s)), round(y + k * (u * s + v * c))

    for points, color in [
        ([(-2, 0), (-2, -9), (2, -14), (5, -13), (2, -8), (2, 0)], GOLD),
        ([(0, -6), (-8, -2), (-14, -4), (-11, 0), (-4, 1), (0, -1), (9, 1), (14, -3), (9, -2)], GOLD),
        ([(0, -6), (-3, -1), (-7, 2), (-3, 3), (2, -1)], LIGHT),
    ]:
        pts = [at(*p) for p in points]
        pygame.draw.polygon(dst, color, pts)
        pygame.draw.lines(dst, INK, True, pts, max(1, round(k)))
    pygame.draw.circle(dst, OCHRE, at(4, -13), max(1, round(k * 1.4)))


def trampoline(dst, x, floor, h, dip):
    k = max(1, round(h / 52))
    rim = floor - h * 0.23
    for side in (-1, 1):
        leg = x + side * h * 0.54
        pygame.draw.line(dst, INK, (leg, rim), (leg, floor), 5 * k)
        pygame.draw.line(dst, LIGHT, (leg, rim), (leg, floor), 2 * k)
    path = [(x + h * 0.67 * i / 10, rim + dip * h * (1 - (i / 10) ** 2)) for i in range(-10, 11)]
    for color, width in ((INK, 8), (MINT, 5), (SHADE, 2)):
        pygame.draw.lines(dst, color, False, path, k * width)
    for pos in (path[0], path[-1]):
        pygame.draw.circle(dst, INK, pos, k * 5)
        pygame.draw.circle(dst, RED, pos, k * 3)
    return rim + (dip - 0.07) * h


def stars(dst, hit, h, t):
    for j in range(3):
        a = t * 4 + j * 2 * pi / 3
        x, y = hit.centerx + cos(a) * h * 0.34, hit.top - h * (0.15 + 0.05 * sin(a))
        pts = []
        for i in range(10):
            r = h * (0.035 if i % 2 else 0.08)
            pts.append((x + r * sin(a + i * pi / 5), y - r * cos(a + i * pi / 5)))
        pygame.draw.polygon(dst, GOLD, pts)
        pygame.draw.lines(dst, INK, True, pts, max(1, round(h / 90)))


def draw(dst, scene, d, n, home):
    w, screen_h = dst.get_size()
    h = min(scene.current_height(), screen_h * 0.32, w * 0.22)
    side = scene.facing
    floor = scene.y
    x, y = scene.x, floor
    enter, first, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    travel = min(h * 1.75, w * 0.39)
    outfit = d.settings["costume"] if d.settings["costume"] != "auto" else d.costume
    angle = scene.spin
    facing = -side if leave else side
    stride = sin(scene.anim * 15) if enter < 1 or leave else 0
    squash = 0
    face = None
    dizzy = False
    if n in (41, 42):
        # Same wind-up. The second performer stops a quarter turn short.
        jump = ease(first, 0.32, 0.89)
        recover = ease(reply, 0.22, 0.38)
        crash = n == 42
        x += side * travel * jump * (1 - ease(reply, 0.48, 0.93))
        y -= h * (0.96 * arc(jump) + 0.13 * pulse(first, 0.89, 1))
        squash = 0.21 * pulse(first, 0.19, 0.36) + 0.15 * pulse(first, 0.85, 0.94)
        angle -= side * ((270 if crash else 360) * jump + 90 * recover * crash)
        if 0.05 < jump < 0.92:
            stride = sin(jump * pi * 2)
            face = "surprised" if crash else None
        if jump == 1 and crash and recover < 1:
            dizzy = True
            face = "blink" if reply < 0.06 else "rage"
        if not crash:
            angle -= side * 25 * pulse(reply, 0.05, 0.23)
            burst(dst, x, y - 0.42 * h, h, ease(reply, 0.05, 0.26))
        burst(dst, x, floor, h, ease(pause, 0, 0.72))
        if 0.48 < reply < 0.93:
            facing = -side
            stride = sin(scene.anim * 14)
    elif n == 43:
        # He carefully clears the peel. It catches up from behind.
        step = ease(first, 0.18, 0.56)
        slip = ease(pause, 0, 0.85)
        recover = ease(reply, 0.29, 0.46)
        x += side * travel * (step + 0.34 * slip) * (1 - ease(reply, 0.56, 0.96))
        y -= h * (0.55 * arc(step) + 0.38 * arc(slip))
        angle += side * (12 * arc(step) + 89 * slip * (1 - recover))
        chase = ease(first, 0.73, 1)
        fly = ease(pause, 0.2, 1)
        px = home + side * travel * (0.49 + 0.51 * chase + fly * 0.77)
        py = floor - h * (0.06 + 0.24 * arc(chase) + 0.9 * arc(fly))
        peel(dst, px, py, h, side * fly * 2 * pi)
        if slip > 0 and recover < 1:
            face = "surprised" if slip < 1 else "rage"
            dizzy = slip == 1
        if 0.56 < reply < 0.96:
            facing = -side
            stride = sin(scene.anim * 17)
    elif n == 44:
        # The net follows the feet under load and springs back at take-off.
        cycles = first * 2 + pause + reply
        f = cycles % 1
        spring = (
            cos(pi * min(1, min(f, 1 - f) / 0.18) / 2) ** 2 * ease(enter) * (1 - ease(reply, 0.8, 1))
        )
        dip = 0.083 * spring - 0.025 * pulse(f, 0.22, 0.32)
        platform = trampoline(dst, home, floor, h, dip)
        lift = arc(max(0, min(1, (f - 0.21) / 0.67)))
        height = (0.37, 0.75, 1.18, 0.43, 0)[int(cycles)]
        y -= (
            (floor - platform + h * height * lift)
            * ease(enter, 0.53, 0.98)
            * (1 - ease(leave, 0, 0.48))
        )
        squash = 0.18 * spring
        angle += side * (360 * ease(f, 0.21, 0.88) if 2 <= cycles < 3 else 12 * lift)
        if 2 <= cycles < 3:
            face = "surprised"
    else:
        roll = ease(first, 0.14, 0.98)
        back = ease(reply, 0.27, 0.92)
        x += side * travel * (roll - back)
        angle -= side * 360 * (roll - back)
        y -= h * 0.09 * abs(sin(2 * pi * (roll - back)))
        squash = 0.12 * abs(sin(pi * (roll - back)))
        dizzy = roll == 1 and back == 0
        if dizzy:
            face = "blink"
        elif back:
            face = "surprised"
    hit = draw_actor(
        dst,
        scene,
        x,
        y,
        outfit=outfit,
        angle=angle,
        facing=facing,
        scale=h / scene.current_height(),
        expression=face,
        stride=stride,
        squash=squash,
        nod=sin(scene.anim * 3),
        support="floor",
    )
    if dizzy:
        stars(dst, hit, h, scene.anim)
    return hit.centerx, round(
        min(
            hit.top - (0.3 * h if dizzy else 0),
            floor - h * (2.15 if n in (41, 42, 44) and not reply else 1.37),
        )
    )
