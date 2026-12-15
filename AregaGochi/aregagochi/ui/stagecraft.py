"""Vaudeville, music and measurements (104–112)."""

from math import pi, sin

from aregagochi.ui.acrobats import pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.acts import camera
from aregagochi.ui.disasters import lens
from aregagochi.ui.props import Prop, box, grip
from aregagochi.ui.stunts import beat, burst, ease


def juggle(p, line, pause, reply):
    for i, color in enumerate((MINT, GOLD, RED)):
        phase = (line * 3 + reply * 2 + i / 3) % 1
        u = 1 - abs(2 * phase - 1)
        x, y = 13 + 36 * u, 18 + 44 * sin(pi * u)
        if i == 2:
            drop = ease(pause)
            x += (62 - x) * drop
            y += (5 - y) * drop ** 2 + 8 * pulse(reply, 0, 0.08)
        p.disc(x, y, 6, INK)
        p.disc(x, y, 5, color)
        p.disc(x - 1, y + 2, 1, LIGHT)
    grip(p)


def music(p, n, line, pause, reply):
    if n == 106:
        tap = 4 * pulse(line, 0.18, 0.27) + 4 * pulse(line, 0.31, 0.4)
        p.pipe([(13, 17), (24, 32 - tap)], 4, SHADE)
        p.disc(24, 32 - tap, 7, INK)
        p.disc(24, 32 - tap, 5, LIGHT)
        for i in range(3):
            a = 35 + 7 * i
            if tap or (pause and reply < 0.65):
                wave = tap + 5 * pulse(reply, i / 10, 0.4 + i / 10)
                p.pipe([(a, 29 - wave), (a + 3, 33), (a, 37 + wave)], 1, GOLD)
    elif n == 107:
        p.pipe([(14, 18), (63, 39)], 6, OCHRE)
        for x, y, r in ((2, 14, 13), (16, 19, 10)):
            p.disc(x, y, r + 1, INK)
            p.disc(x, y, r, OCHRE)
        p.disc(10, 17, 6, INK)
        for i in (-2, 0, 2):
            end = (61, 38 + i)
            if i == 2 and pause:
                p.pipe([(1, 15), (21, 24 + 12 * ease(pause))], 1, LIGHT)
                p.pipe([(41, 18), end], 1, LIGHT)
            else:
                p.pipe([(1, 13 + i + sin(line * 64)), end], 0.6, LIGHT)
        burst(p.dst, *p.point(28, 27), p.unit * 30, pause)
    else:
        box(p, 28, 0, 38, 23, RED)
        for x in range(28, 64, 12):
            p.pipe([(x, 22), (x + 6, 2), (x + 12, 22)], 1, GOLD)
        box(p, 27, 21, 40, 4, LIGHT)
        for i in range(2):
            y = 26 + (18 * abs(sin(line * 53 + i * pi / 2))) * (1 - pause)
            p.pipe([(13, 17 + 4 * i), (38 + 14 * i, y)], 2, OCHRE)
        if pause:
            p.pipe([(36, 25), (44, 17), (48, 21), (59, 10)], 2, INK)
            burst(p.dst, *p.point(47, 25), p.unit * 54, pause)
    grip(p)


def measure(p, n, line, pause, reply):
    if n == 110:
        size = 29 + 17 * ease(pause)
        x, y = 13 + size * 0.67, 17 + size * 0.65
        lens(p.dst, *p.point(x, y), size * p.unit, -p.side, handle_down=True)
        r = 2 + 9 * ease(pause)
        box(p, x - r, y - r, 2 * r, 2 * r, MINT)
    elif n == 111:
        length = 22 + 86 * ease(line, 0.07, 0.86) - 80 * ease(reply, 0.5, 0.61)
        box(p, 13, 12, length, 11, GOLD)
        for i in range(4, int(length), 4):
            p.pipe([(13 + i, 22), (13 + i, 16 if i % 16 == 0 else 19)], 1, INK)
        burst(p.dst, *p.point(42, 18), p.unit * 25, ease(reply, 0.6, 0.71))
    else:
        box(p, 19, 0, 38, 51, SHADE)
        box(p, 23, 33, 30, 14, MINT)
        for i in range(9):
            color = RED if i == int(line * 12) % 9 else LIGHT
            box(p, 24 + 10 * (i % 3), 4 + 10 * (i // 3), 7, 6, color)
        if pause:
            p.pipe([(46, 35), (46, 45), (39, 39), (49, 39)], 1, INK)
        else:
            p.pipe([(39, 44), (46, 44), (39, 35), (46, 35)], 1, INK)
        p.pipe([(13, 17), (26 + 10 * (int(line * 12) % 3), 17)], 2, GOLD)
    grip(p)


def draw(dst, scene, d, n, home):
    w, height = dst.get_size()
    h = min(scene.current_height(), w * 0.2, height * 0.38)
    side, t = scene.facing, scene.anim
    p = Prop(dst, scene.x, scene.y, side, h)
    scale = h / scene.current_height()
    line, pause, reply = (beat(d, i) for i in (1, 2, 3))
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {105: "wizard", 106: "tie", 107: "cowboy", 110: "detective",
                  112: "glasses"}.get(n, "auto")
    count = d.settings["clones"]
    if n == 105:
        rise = ease(pause) * (1 - ease(reply, 0.61, 0.83))
        if rise and count:
            draw_actor(dst, scene, *p.point(49, 26 * rise), scale=scale * 0.48 * rise,
                       facing=-side, outfit="tie", clone=True, nod=sin(t * 5))
        elif rise:
            p.disc(49, 15 + 29 * rise, 7, GOLD)
        box(p, 33, 0, 32, 24, SHADE)
        box(p, 33, 14, 32, 6, RED)
        box(p, 26, 22, 46, 4, INK)
        p.pipe([(13, 17), (41, 29 + 19 * (1 - ease(line)))], 2, LIGHT)
    elif n == 109:
        camera(dst, *p.point(43, 0), h * 0.72, side, 0, t)
        for i in range(min(3, count)):
            x = 79 + 27 * i
            jump = 14 * pulse(pause, i * 0.09, 0.8 + i * 0.09)
            draw_actor(dst, scene, *p.point(x, jump), facing=-side, scale=scale * 0.63,
                       clone=True, outfit=("tie", "cowboy", "night")[i])
        burst(dst, *p.point(55, 25), h, pause)
    hit = draw_actor(dst, scene, scene.x, scene.y, facing=side, outfit=outfit,
                     scale=scale, angle=scene.spin + side * 10 * pulse(pause, 0, 1),
                     support="floor", startled=0.43 < pause and reply < 0.08,
                     stride=sin(t * 14) if d.index in (0, 6) else 0)
    if n == 104:
        juggle(p, line, pause, reply)
    elif n == 105:
        grip(p)
    elif 106 <= n <= 108:
        music(p, n, line, pause, reply)
    elif n >= 110:
        measure(p, n, line, pause, reply)
    return hit.centerx, min(hit.top, round(scene.y - h * 1.47))
