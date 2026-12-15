"""Short ceremonies for the clone troupe (084–090)."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.acrobats import arc, pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.ensemble import desk, paper, sign
from aregagochi.ui.props import Prop
from aregagochi.ui.stunts import beat, burst, ease


def heart(p):
    p.panel([(0, 0), (-9, 10), (-8, 15), (-4, 17), (0, 14), (4, 17), (8, 15), (9, 10)], RED)


def flag(p, t, reverse):
    p.pipe([(0, 0), (0, 55)], 2, GOLD)
    wave = sin(t * 6) * 3
    p.panel(
        [
            (0, 54),
            (16, 53 + wave),
            (35, 54 - wave),
            (32, 44),
            (35, 34 - wave),
            (16, 32 + wave),
            (0, 33),
        ],
        MINT if reverse else RED,
    )
    if reverse:
        text = Prop(p.dst, *p.point(16, 0), 1, p.unit * 52)
        text.pipe([(-6, 48), (6, 48), (-6, 38), (6, 38)], 2, INK)
    else:
        p.disc(15, 43, 5, GOLD)


def mitten(p):
    p.panel([(-6, 0), (-6, 11), (-3, 15), (2, 15), (5, 12), (5, 7), (8, 10), (11, 7), (6, 1)], RED)
    p.pipe([(-6, 0), (6, 0)], 3, LIGHT)


def draw(dst, scene, d, n, home):
    width, height = dst.get_size()
    h = min(scene.current_height(), width * 0.185, height * 0.39)
    side = scene.facing
    x, y = scene.x, scene.y
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    group = ease(enter) * (1 - ease(leave))
    count = min(4, d.settings["clones"])
    k = max(1, round(h / 52))
    scale = h / scene.current_height()
    t = scene.anim
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {
            84: "tie",
            85: "glasses",
            86: "doctor",
            87: "detective",
            88: "helmet",
            89: "tie",
            90: "cloak",
        }[n]

    def prop(u, v, size=1):
        return Prop(dst, home + side * u * h, y - h * (v - 1.9 * (1 - group)), side, h * size)

    ax, ay = x, y
    stride = sin(t * 14) if enter < 1 or leave else 0
    angle = scene.spin
    face = None
    if n == 84:
        angle -= side * 16 * pulse(line, 0.34, 0.84)
        face = "blink" if 0.31 < reply < 0.35 else None
    elif n == 85:
        mirror = prop(1.2, 0)
        mirror.panel([(-22, 0), (-22, 60), (22, 60), (22, 0)], "#4887a0")
        mirror.pipe([(-18, 4), (-18, 56), (18, 56)], 2, LIGHT)
        mirror.pipe([(15, 51), (8, 44)], 2, MINT)
        angle += side * 15 * sin(4 * pi * line)
        ax += side * h * 0.23 * sin(2 * pi * line)
        face = "surprised" if pause else None
    elif n == 86:
        angle += side * 13 * sin(line * 5 * pi)
        face = "rage" if 0.02 < reply < 0.49 else None
    elif n == 87:
        angle -= side * 12 * pulse(line, 0.16, 0.64)
        face = "surprised" if reply else None
    elif n == 88:
        angle += side * 12 * sin(line * 6 * pi)
        face = "surprised" if pause else None
    elif n == 89:
        angle -= side * 23 * pulse(pause, 0, 0.74)
        burst(dst, x + side * 0.55 * h, y - 0.56 * h, h, ease(pause, 0.55, 0.95))
    else:
        face = "rage" if reply else None
        angle -= side * 21 * pulse(reply, 0.1, 0.49)
        ay -= h * 0.26 * pulse(reply, 0.11, 0.51)
    for i in range(count):
        arrival = ease(enter, i * 0.11, 0.64 + i * 0.11) * (1 - ease(leave, 0, 0.66 + 0.11 * i))
        u = 1.02 + 0.61 * i
        lift = 0
        tilt = 0
        size = 0.51
        look = -side
        step = 0
        role = ("tie", "robe", "glasses", "auto")[i]
        if n == 84:
            if i < 2:
                size = 0.69
                u = 1.25 + 0.78 * i
                look = side if i == 0 else -side
                tilt = -look * 14 * ease(line, 0.55, 0.98) * (1 - ease(reply, 0.39, 0.69))
            else:
                u += 0.48
                lift = 0.17 * abs(sin(2 * pi * reply * 4)) if reply < 0.5 else 0
        elif n == 85:
            if i == 0:
                role = "glasses"
                size = 0.82
                u = 1.2 - 0.18 * sin(2 * pi * line) + 0.96 * ease(pause)
                tilt = -side * 15 * sin(4 * pi * line)
            else:
                u = 1.55 + 0.49 * i + 0.63 * ease(pause)
                size = 0.41
                tilt = side * 22 * arc(pause)
        elif n == 86:
            size = 0.37
            u = 0.81 + 0.61 * i
            away = ease(pause, 0.12 * i, 0.62 + 0.12 * i)
            u += 0.73 * away
            lift = 0.25 * abs(sin(line * 4 * pi + i)) * (1 - away) + 0.31 * arc(away)
            if i == count - 1:
                lift -= 0.85 * away * (1 - ease(reply, 0.68, 0.96))
            step = sin(t * 16)
        elif n == 87:
            u += 0.35
            if i == 0:
                role = "helmet"
                tilt = -side * 20 * pulse(line, 0.34, 0.67)
                lift = 0.24 * ease(line, 0.08, 0.46)
        elif n == 88:
            lift = 0.19 * abs(sin(line * 5 * pi + i * 0.34)) * (1 - pause)
            tilt = side * 73 * ease(reply, 0.09 * i, 0.21 + 0.09 * i)
        elif n == 89:
            tilt = side * 9 * pulse(line, 0.15 * i, 0.21 + 0.15 * i)
            role = "tie"
        else:
            scatter = ease(line, 0.21 + 0.12 * i, 0.68 + 0.1 * i)
            escape = width / h * 1.25
            # The last fugitive returns carrying the evidence.
            if i == count - 1:
                scatter *= 1 - ease(pause)
            u += (-1 if i % 2 else 1) * escape * scatter
            step = sin(t * 22)
            look = side if i % 2 == 0 else -side
            if pause:
                look = -side
            tilt = -look * 11 if 0 < scatter < 1 else 0
            lift = 0.36 * arc(scatter)
        cx = home + side * u * h
        cy = y + h * (1.55 * (1 - arrival) - lift)
        draw_actor(
            dst,
            scene,
            cx,
            cy,
            scale=size * scale,
            facing=look,
            outfit=role,
            clone=True,
            angle=tilt,
            stride=step,
            nod=sin(t * 3 + i),
            support="floor",
        )
        if n == 89:
            sign(
                Prop(dst, cx + side * 0.18 * h, cy - 0.27 * h, side, h * 0.75),
                "yes" if pause > 0.1 * i else "no",
            )
        if n == 90 and i == count - 1:
            sign(Prop(dst, cx + side * 0.11 * h, cy - 0.27 * h, side, h * 0.94), "no")
    hit = draw_actor(
        dst,
        scene,
        ax,
        ay,
        facing=-side if leave else side,
        outfit=outfit,
        angle=angle,
        stride=stride,
        expression=face,
        nod=sin(t * 3),
        scale=scale,
        support="floor",
    )
    if n == 84:
        together = ease(line, 0.16, 0.72)
        for j in (-1, 1):
            center = prop(1.64 + j * (0.42 - 0.33 * together), 1.04).point(0, 0)
            for c, r in [(INK, 0.18), (GOLD, 0.16)]:
                pygame.draw.circle(dst, c, center, round(h * r), k * (3 if c == INK else 2))
        if pause:
            for i in range(3):
                heart(prop(1.65 + 0.47 * (i - 1), 0.87 + 0.31 * arc(reply) + i * 0.05, 0.61 * pause))
    elif n == 85:
        # The reflection leaves the mirror to avoid carrying the garbage.
        bag = prop(0.58 + 0.61 * ease(pause), 0.03)
        bag.panel([(-11, 0), (-14, 9), (-6, 18), (0, 20), (8, 18), (14, 9), (10, 0)], SHADE)
        bag.pipe([(-4, 20), (4, 20)], 2, MINT)
        bag.pipe([(-8, 6), (-6, 12)], 1, LIGHT)
    elif n == 86:
        fly = ease(line, 0.21, 0.91)
        mitten(prop(0.48 + 2.69 * fly, 0.38 + 0.68 * arc(fly) - 0.28 * ease(pause)))
    elif n == 87:
        desk(prop(0.72, 0, 0.8))
        paper(prop(0.97 - 0.54 * ease(line, 0.15, 0.7), 0.37, 0.88), pause > 0.56)
        signal = prop(2.31, 1.01)
        signal.panel([(-13, 0), (-13, 8), (13, 8), (13, 0)], SHADE)
        for i in (-1, 1):
            signal.disc(i * 6, 5, 5, RED if i < 0 else MINT)
        if reply:
            # Gentle movement rather than a flashing light.
            signal.disc(7 * sin(t * 4), 6, 2, LIGHT)
    elif n == 88:
        flag(prop(1.91, 0.41 + 0.25 * arc(pause)), t, pause > 0.5)
    elif n == 89:
        desk(prop(0.67, 0, 0.82))
        page = prop(0.68, 0.37 + 0.32 * arc(pause), 0.93)
        paper(page, reply > 0)
        if pause > 0.42:
            page.pipe([(-5, 3), (6, 17)], 2, RED)
    else:
        gate = prop(0.68, 0.05)
        gate.pipe([(0, 0), (0, 20)], 4, SHADE)
        lift = ease(line, 0.06, 0.27) * (1 - ease(pause))
        for i in range(8):
            a = i * 6
            gate.pipe(
                [
                    (a * cos(lift * 1.53), 20 + a * sin(lift * 1.53)),
                    ((a + 6) * cos(lift * 1.53), 20 + (a + 6) * sin(lift * 1.53)),
                ],
                3,
                RED if i % 2 else LIGHT,
            )
    return hit.centerx, round(min(hit.top, y - h * 1.63))
