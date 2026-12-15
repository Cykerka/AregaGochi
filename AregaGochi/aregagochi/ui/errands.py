"""Refreshments, shopping and the royal entrance (113–120)."""

from math import pi, sin

from aregagochi.ui.acrobats import pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop, box, grip
from aregagochi.ui.stunts import beat, burst, ease


def coffee(p, line, pause, reply):
    box(p, 34, 0, 42, 52, SHADE)
    box(p, 37, 6, 36, 26, INK)
    box(p, 51, 29, 8, 7, LIGHT)
    p.disc(43, 42, 4, MINT if line > 0.28 else RED)
    if 0.28 < line < 0.94:
        p.pipe([(55, 29), (55, 16)], 2, OCHRE)
    take = ease(pause)
    x, y = 55 - 31 * take, 6 + 6 * take
    p.pipe([(x - 7, y + 2), (x - 13, y + 4), (x - 13, y + 9), (x - 7, y + 9)], 2, LIGHT)
    box(p, x - 8, y, 16, 11, LIGHT)
    if line > 0.37:
        p.pipe([(x - 6, y + 10), (x + 6, y + 10)], 2, OCHRE)
        for i in range(2):
            a = x + 6 * i - 3
            p.pipe([(a, y + 14), (a + 2 * sin(reply * 31 + i), y + 18), (a, y + 23)], 1, LIGHT)
    if take:
        grip(p)


def pizza(p, scene, scale, count, line, pause, reply):
    if count:
        draw_actor(p.dst, scene, *p.point(92, 0), scale=scale * 0.8, facing=-p.side,
                   outfit="chef", clone=True, nod=2 * sin(line * 21), support="floor")
    x = 56 - 21 * ease(line, 0.42, 0.94)
    box(p, x - 22, 14, 44, 6, OCHRE)
    lid = 1 - ease(pause)
    box(p, x - 22, 20, 44, 4 + 29 * (1 - lid), LIGHT)
    if pause:
        p.disc(x, 20 + 14 * pause, 14 * pause, GOLD)
        for u, v in [(-6, 0), (5, 5), (3, -6)]:
            p.disc(x + u * pause, 20 + (14 + v) * pause, 3 * pause, RED)
        lift = pulse(reply, 0.07, 0.64)
        p.panel([(x, 34), (x + 9, 44), (x - 3, 48)], LIGHT)
        a, b = x - 16 * lift, 34 + 13 * lift
        p.panel([(a, b), (a + 9, b + 10), (a - 3, b + 14)], GOLD)
        p.disc(a + 2, b + 8, 2, RED)
    grip(p)


def machine(p, n, line, pause, reply):
    shake = 4 * sin(31 * pause) * pulse(pause, 0, 1) if n == 116 else 0
    x = 32 + shake
    box(p, x, 0, 48, 65, SHADE)
    if n == 115:
        light = ease(line, 0.14, 0.35) * (1 - ease(reply, 0.35, 0.52))
        light += pulse(reply, 0.63, 0.98)
        box(p, x + 3, 4, 42, 57, LIGHT)
        for y in (20, 40):
            box(p, x + 4, y, 40, 2, MINT)
        width = 44 * (1 - light)
        box(p, x + 46 - width, 2, width + 1, 61, MINT)
        p.pipe([(x + 49 - width, 24), (x + 49 - width, 35)], 2, SHADE)
        return
    box(p, x + 4, 32, 40, 27, MINT)
    box(p, x + 7, 8, 34, 9, INK)
    if n == 116:
        for i, color in enumerate((RED, GOLD, SHADE)):
            box(p, x + 7 + 12 * i, 36, 9, 17, color)
        box(p, x + 6, 23, 12, 3, INK)
        coin = ease(line, 0.12, 0.46)
        if coin < 1:
            p.disc(13 + 31 * coin, 17 + 7 * coin + 17 * sin(pi * coin), 4, GOLD)
        burst(p.dst, *p.point(54, 12), p.unit * 28, ease(reply, 0.04, 0.16))
    else:
        for i in range(3):
            p.disc(x + 12 + 12 * i, 45, 2, INK)
        for i in range(6):
            fly = ease(pause + reply * 4, i * 0.42, 1.4 + i * 0.42)
            if fly:
                a = 54 + (i * 14 - 30) * fly
                b = 12 * (1 - fly) + (42 + 3 * i) * sin(pi * fly)
                box(p, a - 9, b, 18, 9, MINT)
                p.disc(a, b + 4, 3, GOLD)


def draw(dst, scene, d, n, home):
    w, height = dst.get_size()
    h = min(scene.current_height(), w * 0.2, height * 0.36)
    scale = h / scene.current_height()
    side, t = scene.facing, scene.anim
    p = Prop(dst, scene.x, scene.y, side, h)
    line, pause, reply = (beat(d, i) for i in (1, 2, 3))
    reset = 1 - ease(beat(d, 4))
    outfit = d.settings["costume"]
    if outfit == "auto" and n in (119, 120):
        outfit = "cloak"
    x, y = scene.x, scene.y
    sit = 0
    stride = sin(t * 14) if d.index in (0, 6) else 0
    if n == 119:
        rise = ease(line, 0.14, 0.66)
        box(p, 30, 0, 58, 5 + 67 * rise, GOLD)
        box(p, 35, 4, 48, 2 + 60 * rise, RED)
        for a in (33, 59, 85):
            p.disc(a, 5 + 67 * rise, 4, GOLD)
        box(p, 29, 0, 60, 16, OCHRE)
        sit = ease(pause) * reset
        x, y = p.point(59 * sit, 16 * sit + 29 * sin(pi * sit))
    elif n == 120:
        length = 127 * ease(line, 0.03, 0.39)
        box(p, -10, 0, 10 + length, 5, RED)
        p.disc(length, 6, 6, GOLD)
        walk = ease(line, 0.4, 0.95) * (1 - ease(reply, 0.11, 0.84))
        x, y = p.point(99 * walk, 5)
        if 0 < walk < 1:
            stride = sin(t * 16)
            if reply:
                side *= -1
    hit = draw_actor(dst, scene, x, y, facing=side, outfit=outfit, scale=scale,
                     support="floor", squash=0.15 * sit, stride=stride, angle=scene.spin,
                     startled=n in (116, 118) and pause > 0.4 and reply < 0.13)
    if n == 113:
        coffee(p, line, pause, reply)
    elif n == 114:
        pizza(p, scene, scale, d.settings["clones"], line, pause, reply)
    elif n in (115, 116, 118):
        machine(p, n, line, pause, reply)
    elif n == 117:
        fly = ease(reply, 0.41, 0.86)
        a, b = 36 + 27 * fly + 4 * sin(t * 3), 47 + 27 * fly
        r = 3 + 15 * ease(line, 0.12, 0.9) - 14 * fly
        p.pipe([(13 + 50 * fly, 17 + 31 * fly), (a, b - r)], 1, LIGHT)
        p.disc(a, b, r + 1, INK)
        p.disc(a, b, r, RED)
        p.disc(a - r / 3, b + r / 3, r / 5, LIGHT)
        grip(p)
    return hit.centerx, min(hit.top, round(scene.y - h * 1.64))
