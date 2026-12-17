"""Small ensemble plays. The supporting cast enters from below the desktop."""

import itertools
from math import pi, sin

import pygame

from aregagochi.ui.acrobats import arc, pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop
from aregagochi.ui.stunts import beat, ease


def paper(p, marked=False):
    p.panel([(-8, 0), (-8, 21), (5, 21), (8, 18), (8, 0)], LIGHT)
    for y in (16, 12, 8):
        p.pipe([(-5, y), (4, y)], 0.7, SHADE)
    if marked:
        p.disc(3, 6, 4, RED)
        p.disc(3, 6, 2, LIGHT)


def case(p):
    p.pipe([(-5, 17), (-5, 21), (5, 21), (5, 17)], 2, GOLD)
    p.panel([(-15, 0), (-15, 17), (15, 17), (15, 0)], "#8c493c")
    p.pipe([(-14, 10), (14, 10)], 1, "#ed994e")
    for i in (-8, 8):
        p.pipe([(i, 7), (i, 13)], 2, GOLD)


def vote_box(p):
    p.panel([(-17, 0), (-17, 20), (17, 20), (17, 0)], "#7b8fae")
    p.pipe([(-19, 21), (19, 21)], 3, LIGHT)
    p.pipe([(-10, 21), (10, 21)], 1, INK)
    p.pipe([(-6, 12), (-2, 7), (6, 16)], 2, MINT)


def desk(p):
    for x in (-26, 26):
        p.pipe([(x, 0), (x, 21)], 4, "#81403c")
    p.pipe([(-32, 22), (32, 22)], 4, "#df9262")


def sign(p, which):
    p.pipe([(0, 0), (0, 19)], 2, "#cc8852")
    p.panel([(-14, 12), (-14, 28), (14, 28), (14, 12)], LIGHT)
    p = Prop(p.dst, p.x, p.y, 1, p.unit * 52)
    if which == "zzz":
        p.pipe([(-5, 24), (5, 24), (-5, 16), (5, 16)], 2, SHADE)
    elif which == "no":
        for s in [-1, 1]:
            p.pipe([(-5, 20 + s * 5), (5, 20 - s * 5)], 2, RED)
    else:
        p.pipe([(-6, 20), (-1, 16), (7, 25)], 2, MINT)


def soup(p, t):
    p.panel([(-15, 11), (15, 11), (9, 0), (-9, 0)], MINT)
    p.pipe([(-17, 12), (17, 12)], 2, LIGHT)
    p.pipe([(-12, 12), (12, 12)], 1, "#cd6230")
    for j in (-6, 5):
        pts = [p.point(j + sin(t * 5 + a) * 2, 16 + a * 2) for a in range(6)]
        pygame.draw.lines(p.dst, LIGHT, False, pts, max(1, round(p.unit)))


def office(dst, scene, d, n, home):
    w, height = dst.get_size()
    h = min(scene.current_height(), height * 0.39, w * 0.183)
    side = scene.facing
    x, y = scene.x, scene.y
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    group = ease(enter) * (1 - ease(leave))
    t = scene.anim
    scale = h / scene.current_height()
    count = min(4, d.settings["clones"])
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {73: "chef", 76: "glasses", 77: "glasses", 74: "auto"}.get(n, "tie")

    def prop(u, v=0, size=1):
        return Prop(dst, home + side * h * u, y - h * (v - 1.85 * (1 - group)), side, h * size)

    def mate(cx, cy, i, tilt, step, role, size=0.49, look=None):
        draw_actor(
            dst,
            scene,
            cx,
            cy,
            scale=scale * size,
            facing=look or -side,
            clone=True,
            angle=tilt,
            outfit=role,
            nod=sin(t * 2 + i),
            stride=step,
            support="floor",
        )

    ax, ay = x, y
    lean = scene.spin
    face = None
    facing = -side if leave else side
    stride = sin(t * 16) if enter < 1 or leave else 0
    if n in (71, 76):
        board = prop(2.02, 0.72)
        board.panel([(-60, 0), (-60, 44), (60, 44), (60, 0)], "#245552")
        board.pipe([(-62, 0), (62, 0)], 3, "#cb8652")
        if n == 71:
            points = [(-52, 8), (-32, 16), (-21, 9), (-8, 22), (7, 19), (25, 36)]
            for j, (a, b) in enumerate(itertools.pairwise(points)):
                u = ease(line, j * 0.14, (j + 1) * 0.14)
                if u:
                    board.pipe([a, (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))], 1.4, MINT)
            if pause:
                board.pipe([(25, 36), (25 + 20 * pause, 36 - 49 * pause)], 2, RED)
            lean -= side * 13 * pulse(line, 0.07, 0.76)
            face = "surprised" if pause else None
        else:
            # Chalk tally. One pupil keeps erasing the last stroke.
            for j in range(4):
                up = ease(line, 0.03 + 0.15 * j, 0.14 + 0.15 * j)
                if j == 3:
                    up *= 1 - ease(pause)
                if up:
                    board.pipe([(-37 + j * 18, 9), (-32 + j * 18, 9 + 24 * up)], 2, LIGHT)
            if pause:
                eraser = prop(2.42, 1.31 - 0.42 * pause)
                eraser.pipe([(-9, 0), (9, 0)], 5, GOLD)
            face = "rage" if reply else None
    elif n == 69:
        lean -= side * 15 * pulse(line, 0.22, 0.86)
        face = "surprised" if pause else None
    elif n == 70:
        face = "rage" if 0.14 < reply < 0.51 else None
        lean += side * 16 * pulse(reply, 0.16, 0.37)
    elif n == 72:
        face = "surprised" if line > 0.52 and reply < 0.55 else None
        lean += side * (12 * sin(line * 9) * pulse(line, 0.04, 0.56))
    elif n == 74:
        # Walk to the end of the queue. Everyone follows, making him first again.
        trip = ease(line, 0.21, 0.83) * (1 - ease(reply, 0.47, 0.91))
        ax += side * h * 2.69 * trip
        ay -= h * 0.1 * abs(sin(trip * pi * 7))
        if 0 < trip < 1:
            stride = sin(t * 16)
        facing = -side if trip and reply else side
        face = "rage" if pause and reply < 0.5 else None
    elif n == 75:
        lean -= side * 12 * sin(line * 4 * pi)
        face = "surprised" if pause else None
    elif n == 77:
        lean += side * 16 * pulse(reply, 0.18, 0.49)
        face = "blink" if 0.34 < reply < 0.41 else None
    elif n == 68:
        lean -= side * 17 * ease(reply, 0.2, 0.67)
        face = "blink" if reply > 0.57 and not leave else None
    if n == 74:
        sign(prop(0.79, 0.04), "yes")
    for i in range(max(0, count - int(n == 73))):
        progress = ease(enter, 0.12 * i, 0.6 + 0.12 * i) * (1 - ease(leave, 0, 0.66 + 0.11 * i))
        u = 1.27 + 0.55 * i
        v = -1.13 * (1 - progress)
        step = tilt = 0.0
        suit = ("glasses", "tie", "robe", "helmet")[i]
        look = -side
        if n == 67:
            go = ease(line, 0.04 + 0.18 * i, 0.17 + 0.18 * i)
            u -= 0.20 * go
            v += 0.19 * arc(go)
            tilt = side * arc(go) * 22
        elif n == 68:
            v += 0.18 * pulse(line, 0.06 + 0.16 * i, 0.24 + 0.16 * i)
            tilt = side * 76 * ease(reply, 0.08 + 0.11 * i, 0.17 + 0.11 * i)
            u += 0.12 * i
        elif n == 69:
            tilt = side * 21 * pulse(line, 0.14 * i, 0.14 * i + 0.27)
            if i == 0:
                u -= 0.36 * ease(line, 0.12, 0.46)
                suit = "tie"
        elif n == 70 and i == 0:
            u += 1.95 * ease(line, 0.12, 0.77) * (1 - ease(pause))
            step = sin(t * 19)
            look = side if not pause else -side
            tilt = side * 12 * arc(pause)
        elif n == 71:
            tilt = side * (8 * line + 54 * ease(reply, 0.06 * i, 0.16 + 0.06 * i))
        elif n == 72:
            tilt = side * 15 * pulse(line, 0.15 * i, 0.15 * i + 0.39)
            u += 0.36 * ease(reply, 0, 0.25)
        elif n == 73:
            u += 0.22
            if i == 0:
                suit = "chef"
                v += 0.25 * arc(pause)
        elif n == 74:
            shift = ease(pause, 0.05 * i, 0.65 + 0.11 * i) * (1 - ease(reply, 0.56, 0.91))
            u -= 0.53 * ease(line, 0.1, 0.19)
            u += shift * (2.34 - 0.30 * i)
            v += 0.38 * arc(shift)
            step = sin(t * 19) if 0 < shift < 1 else 0
        elif n == 75:
            cycle = ease(pause, 0.02 * i, 0.72 + 0.07 * i)
            u += 0.32 * sin(pi * cycle)
            v += 0.41 * arc(cycle)
            tilt = side * 360 * cycle
        elif n == 76 and i == min(2, count - 1):
            v += 0.58 * arc(ease(line, 0.7, 1))
            tilt = side * 19 * arc(pause)
        elif n == 77:
            tilt = side * 23 * pulse(line, 0.16 * i, 0.27 + 0.16 * i)
        cx = home + side * u * h
        cy = y - v * h
        mate(cx, cy, i, tilt, step, suit, look=look)
        if n == 68 and reply < 0.35:
            sign(Prop(dst, cx + side * 0.19 * h, cy - 0.29 * h, side, h * 0.72), "zzz")
        if n == 75 and line > 0.06 + i * 0.19:
            p = Prop(dst, cx, cy - 0.61 * h, side, h)
            p.disc(0, 0, 4, GOLD if not pause else RED)
        if n == 77:
            paper(Prop(dst, cx, cy - h * 0.04, side, h * 0.48), reply > 0.07 + 0.12 * i)
    hit = draw_actor(
        dst,
        scene,
        ax,
        ay,
        scale=scale,
        facing=facing,
        outfit=outfit,
        angle=lean,
        expression=face,
        stride=stride,
        nod=sin(t * 3),
        support="floor",
    )
    if n == 67:
        for i in range(count):
            vote = ease(line, 0.05 + 0.18 * i, 0.22 + 0.18 * i)
            if 0 < vote < 1:
                paper(prop(0.79 + 0.55 * i * (1 - vote), 0.21 + 0.62 * arc(vote), 0.49), True)
        vote_box(prop(0.67))
        if reply:
            sign(prop(0.67, 0.41 + 0.32 * ease(reply, 0, 0.19)), "zzz")
    elif n == 68 and reply:
        sign(prop(0.54, 0.04), "zzz")
    elif n == 69:
        desk(prop(0.69, 0, 0.78))
        for i in range(4):
            reach = ease(line, i * 0.18, 0.22 + i * 0.18)
            if reach:
                paper(
                    prop(
                        0.63 + 0.48 * (1 - reach) + 0.035 * i,
                        0.35 + 0.28 * arc(reach) + i * 0.028,
                        0.68,
                    ),
                    pause > 0.19 * i,
                )
    elif n == 70:
        u = 1.15 + 1.95 * ease(line, 0.12, 0.77) * (1 - ease(pause))
        case(prop(u - 0.25, 0.08 + 0.68 * arc(pause), 0.72))
    elif n == 71:
        p = prop(0.22, 0.38)
        p.pipe([(0, 0), (24, 11 + 31 * line - 44 * pause)], 1, LIGHT)
    elif n == 72:
        # A moth is the only thing left in the wallet.
        p = prop(0.34, 0.27)
        p.panel([(-8, 0), (-8, 12), (9, 8), (9, 0)], "#a05c38")
        fly = ease(line, 0.25, 0.95)
        if fly:
            moth = prop(0.36 + fly * 1.44, 0.44 + 0.47 * fly + 0.15 * sin(t * 4))
            for j in (-1, 1):
                moth.disc(j * 3, 0, 2.6 + 1.4 * sin(t * 19), GOLD)
            moth.pipe([(0, -3), (0, 3)], 1, SHADE)
    elif n == 73:
        desk(prop(0.85, 0, 0.87))
        p = prop(0.85, 0.41, 0.82)
        if pause and count:
            cx, cy = p.point(0, 5 + 8 * ease(pause))
            mate(cx, cy, 0, 0, 0, "chef", 0.23)
        soup(p, t)
    elif n == 75:
        paper(prop(0.33, 0.22, 0.83), bool(reply))
    elif n == 76:
        prop(0.22, 0.41).pipe([(0, 0), (24, 34 - 27 * reply)], 1, GOLD)
    elif n == 77:
        fly = ease(reply, 0.06, 0.37)
        if fly:
            p = prop(2.91 - 2.57 * fly, 0.49 + 0.68 * arc(fly))
            p.panel([(-11, 0), (9, 6), (5, 0), (9, -5)], LIGHT)
            p.pipe([(-8, 0), (5, 0)], 1, SHADE)
    return hit.centerx, round(min(hit.top, y - h * 1.71))
