"""Packing, cleaning and building (097–102)."""

from math import pi, sin

from aregagochi.ui.acrobats import pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop, box, grip
from aregagochi.ui.stunts import beat, burst, ease


def suitcase(p, line, pause, reply):
    close = ease(pause)
    lift = pulse(reply, 0.09, 0.38)
    case = Prop(p.dst, *p.point(22, 10 * lift), p.side, p.unit * 52)
    case.pipe([(-9, 17), (0, 17), (0, 9)], 3, GOLD)
    for i, color in enumerate((LIGHT, RED, MINT)):
        toss = ease(line, 0.08 + i * 0.27, 0.31 + i * 0.27)
        if toss:
            box(case, -9 + 14 * toss, 17 + 21 * sin(toss * pi) - 9 * toss + i * 4,
                23, 6, color)
    box(case, 0, 0, 36, 14, OCHRE)
    dx, dy = 24 - 60 * close, 27 * (1 - close) + 19 * sin(pi * close)
    case.panel([(36, 14), (36, 21), (36 + dx, 21 + dy), (36 + dx, 14 + dy)], OCHRE)
    box(case, 15, 11, 6, 6, GOLD)
    p.pipe([(13, 17), (13, 17 + 10 * lift)], 3, GOLD)
    grip(p)
    burst(p.dst, *p.point(39, 4), 26 * p.unit, ease(reply, 0.38, 0.47))


def clean(p, vacuum, line, pause, reply):
    sweep = ease(line, 0.11, 0.91)
    swept = 31 + 35 * sweep
    end = swept + 4 * sin(6 * pi * sweep) - 22 * ease(pause)
    for i in range(10):
        x = 33 + i * 4
        if vacuum and x < swept + 7:
            continue
        p.disc(max(x, swept + 7 + i % 3), 2 + i % 4, 2, GOLD if i % 2 else LIGHT)
    if vacuum:
        p.pipe([(13, 17), (24, 27), (end, 5)], 4, SHADE)
        box(p, end - 8, 0, 17, 6, RED)
        feed = ease(reply, 0.03, 0.21)
        if feed < 1:
            x = 78 - 34 * feed
            y = 2 + 18 * sin(feed * pi)
            page = Prop(p.dst, *p.point(x, y), p.side, p.unit * 52 * (1 - feed))
            box(page, -7, 0, 14, 18, LIGHT)
            for i in (4, 8, 12):
                page.pipe([(-4, i), (4, i)], 1, SHADE)
        burst(p.dst, *p.point(end, 6), p.unit * 31, ease(reply, 0.21, 0.32))
    else:
        p.pipe([(7, 20), (end, 10)], 2, OCHRE)
        p.panel([(end, 12), (end + 8, 1), (end - 7, 1)], GOLD)
        if reply > 0.15:
            p.pipe([(77, 0), (77, 22)], 2, LIGHT)
            box(p, 67, 17, 20, 10, RED)
            p.pipe([(71, 22), (83, 22)], 1, LIGHT)
    grip(p)


def paint(p, line, pause, reply):
    box(p, 36, 0, 53, 57, SHADE)
    progress = 3 * ease(line, 0.07, 0.97)
    for i in range(3):
        amount = min(1, max(0, progress - i))
        if amount:
            x = 39 + i * 16
            y = 4 if i != 1 else 52 - 48 * amount
            box(p, x, y, 15, 48 * amount, MINT)
    rest = ease(pause)
    x = 46 + 16 * (ease(progress, 0.93, 1.07) + ease(progress, 1.93, 2.07)) - 50 * rest
    y = 4 + (48 * (1 - abs(progress % 2 - 1))) * (1 - rest)
    p.pipe([(13, 17), (x - 10, y), (x, y)], 2, LIGHT)
    box(p, x - 7, y - 3, 15, 6, GOLD)
    grip(p)
    if pause:
        p.disc(54, 48 - 45 * ease(reply, 0.13, 0.79), 3, GOLD)


def build(p, door, line, pause, reply):
    if door:
        flash = ease(pause)
        if flash > 0.3:
            box(p, 32, 0, 48, 66, OCHRE)
            box(p, 36, 0, 40, 62, SHADE)
            width = 40 - 35 * pulse(reply, 0.08, 0.45)
            box(p, 36, 0, width, 62, RED)
            p.disc(36 + width * 0.8, 31, 3, GOLD)
        burst(p.dst, *p.point(54, 32), 65 * p.unit, flash)
        p.pipe([(13, 17), (33, 29 + 18 * pulse(line, 0.5, 1))], 2, GOLD)
        grip(p)
        return
    for i in range(12):
        u = ease(12 * line, i, i + 1)
        if u:
            x = 32 + 19 * (i % 3) + 8 * ((i // 3) % 2)
            y = 10 * (i // 3) + pulse(pause, 0, 1) * (i % 3)
            box(p, 14 + (x - 14) * u, 17 + (y - 17) * u + 22 * sin(pi * u),
                19, 10, RED if i % 2 else OCHRE)
    sag = ease(reply, 0.18, 0.34)
    if pause:
        box(p, 40, 40 + 20 * (1 - ease(pause)) - 2 * sag, 57, 5, LIGHT)


def draw(dst, scene, d, n, home):
    width, height = dst.get_size()
    h = min(scene.current_height(), width * 0.22, height * 0.4)
    p = Prop(dst, scene.x, scene.y, scene.facing, h)
    line, pause, reply = (beat(d, i) for i in (1, 2, 3))
    outfit = d.settings["costume"]
    if outfit == "auto" and n >= 100:
        outfit = "helmet"
    recoil = {97: pulse(reply, 0.3, 0.48), 98: pulse(reply, 0.18, 0.35),
              101: pulse(pause, 0, 1), 102: pulse(pause, 0.25, 1)}.get(n, 0)
    hit = draw_actor(dst, scene, scene.x, scene.y, scale=h / scene.current_height(),
                     facing=scene.facing, outfit=outfit, support="floor",
                     stride=sin(scene.anim * 14) if d.index in (0, 6) else 0,
                     angle=scene.spin + scene.facing * 12 * recoil, startled=recoil > 0.5)
    if n == 97:
        suitcase(p, line, pause, reply)
    elif n in (98, 99):
        clean(p, n == 98, line, pause, reply)
    elif n == 100:
        paint(p, line, pause, reply)
    else:
        build(p, n == 102, line, pause, reply)
    return hit.centerx, min(hit.top, round(scene.y - h * 1.42))
