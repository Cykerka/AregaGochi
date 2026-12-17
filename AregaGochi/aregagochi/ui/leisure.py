"""Leisure acts 091–096. Props use the actor's mirrored 52-unit grid."""

from math import sin

from aregagochi.ui.acrobats import pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, SKIN, draw_actor
from aregagochi.ui.props import Prop, grip
from aregagochi.ui.stunts import beat, burst, ease


def fishing(p, line, pause, reply, t):
    cast = ease(line, 0.08, 0.29)
    lift = ease(pause) * (1 - ease(reply, 0.46, 0.63))
    tug = pulse(line, 0.79, 1)
    tip = (29 + 37 * cast - 20 * lift, 65 - 23 * cast + 26 * lift - 9 * tug)
    p.pipe([(9, 14), (34, 40 + 15 * lift), tip], 2, OCHRE)
    grip(p)
    x = tip[0] + 8 * sin(t * 4) * lift
    y = (1 - cast) * 39 + 8 + 33 * lift + sin(t * 6) - 5 * tug
    p.pipe([tip, (x, y)], 1, LIGHT)
    p.disc(x, y, 3, RED)
    if lift:
        fish = Prop(p.dst, *p.point(x, y), p.side, p.unit * 52 * lift)
        fish.panel([(0, 0), (8, -8), (2, -18), (7, -24), (-7, -24),
                    (-2, -18), (-8, -8)], MINT)
        fish.pipe([(-6, -6), (6, -6)], 2, INK)
        for i in (-3, 3):
            fish.disc(i, -6, 2, LIGHT)
        fish.panel([(0, -10), (3, -14), (0, -18), (-2, -14)], RED)
    for i in range(3):
        a = 41 + i * 19
        p.pipe([(a, 2), (a + 8, 4 + sin(t * 4 + i)), (a + 17, 2)], 1, MINT)
    burst(p.dst, *p.point(66, 5), p.unit * 32, ease(reply, 0.6, 0.71))


def television(p, scene, line, pause, reply, scale, outfit):
    p.pipe([(51, 59), (63, 44), (80, 57)], 2, LIGHT)
    p.panel([(35, 0), (35, 46), (96, 46), (96, 0)], OCHRE)
    p.panel([(39, 5), (39, 42), (83, 42), (83, 5)], SHADE)
    for y in (12, 23, 34):
        p.disc(89, y, 3, GOLD)
    if pause > 0.45:
        draw_actor(p.dst, scene, *p.point(61, 6), facing=-p.side, clone=True,
                   scale=scale * 0.51, outfit=outfit, nod=2 * sin(scene.anim * 5),
                   expression="blink" if 0.32 < reply < 0.36 else None)
    elif line > 0.49:
        for i, color in enumerate((LIGHT, GOLD, MINT, RED, INK)):
            p.pipe([(45 + i * 8, 9), (45 + i * 8, 38)], 7, color)
    p.y -= p.unit * 52 * 0.14 * pulse(pause, 0.48, 1)
    p.pipe([(10, 16), (25, 23)], 5, SHADE)
    p.disc(23, 23, 2, RED)
    grip(p)
    burst(p.dst, *p.point(25, 24), p.unit * 16, ease(line, 0.46, 0.56))


def draw(dst, scene, d, n, home):
    width, height = dst.get_size()
    h = min(scene.current_height(), width * 0.21, height * 0.37)
    scale = h / scene.current_height()
    side, t = scene.facing, scene.anim
    x, floor = scene.x, scene.y
    line, pause, reply = (beat(d, i) for i in (1, 2, 3))
    reset = 1 - ease(beat(d, 4))
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {91: "beach", 93: "night", 95: "chef"}.get(n, "auto")
    base = Prop(dst, x, floor, side, h)
    angle, support = scene.spin, floor
    hide = 0
    startled = False
    if n == 91:
        angle += side * 13 * pulse(pause, 0, 1)
    elif n == 92:
        startled = 0.5 < pause and reply < 0.16
        support -= h * 0.14 * pulse(pause, 0.48, 1)
    elif n == 93:
        # Both the seat and the silhouette use the same spring displacement.
        sit = ease(pause) * reset
        recline = ease(reply, 0.08, 0.29) * reset
        seat = 14 - 4 * pulse(pause, 0.66, 1) - 2 * pulse(reply, 0.22, 0.32)
        sofa = Prop(dst, *base.point(31, 15 * (1 - ease(line, 0.12, 0.59))), side, h)
        sofa.panel([(-7, 2), (-7, 36), (63, 36), (63, 2)], "#733853")
        for i in range(3):
            sofa.disc(6 + 21 * i, 26, 2, GOLD)
        sofa.panel([(-9, 4), (-9, seat), (65, seat), (65, 4)], RED)
        for leg in (-4, 60):
            sofa.pipe([(leg, 4), (leg, 0)], 3, OCHRE)
        x += side * h * 1.12 * sit
        support -= h * (seat * sit / 52 + 0.47 * pulse(pause, 0, 1))
        angle = side * 85 * recline
    elif n == 94:
        rise = ease(line, 0.16, 0.71)
        apex = 5 + 66 * rise
        base.panel([(22, 0), (63, apex), (105, 0)], MINT)
        base.panel([(41, 0), (63, apex * 0.8), (85, 0)], SHADE)
        base.pipe([(63, apex), (114, 1)], 1, LIGHT)
        hide = ease(pause) * reset
        x += side * h * 1.2 * hide
        scale *= 1 - 0.33 * hide
    elif n == 95:
        startled = 0.3 < reply < 0.46
        angle += side * 14 * pulse(reply, 0.28, 0.49)
    stride = sin(t * 14) if d.index in (0, 6) or (n == 94 and 0 < hide < 1) else 0
    hit = draw_actor(dst, scene, x, support, outfit=outfit, facing=side, scale=scale,
                     angle=angle, stride=stride, support="floor", startled=startled)
    if n == 91:
        fishing(base, line, pause, reply, t)
    elif n == 92:
        television(base, scene, line, pause, reply, scale, outfit)
    elif n == 93 and not pause:
        base.pipe([(12, 17), (25, 17)], 4, SKIN)
        grip(base)
    elif n == 94:
        flap = 13 * hide * (1 - ease(reply, 0.16, 0.38))
        if flap:
            base.panel([(41, 0), (63, 57), (41 + flap, 0)], GOLD)
            base.panel([(85, 0), (63, 57), (85 - flap, 0)], GOLD)
    elif n == 95:
        for sign in (-1, 1):
            base.pipe([(43, 5 - sign * 4), (76, 5 + sign * 4)], 5, OCHRE)
        heat = ease(line, 0.09, 0.43)
        for i, color in enumerate((RED, GOLD, RED)):
            a = 44 + 10 * i
            base.panel([(a, 9), (a + 6, 10 + heat * (19 + 5 * sin(t * 9 + i))),
                        (a + 12, 9)], color)
        tip = (57 - 27 * ease(reply, 0.27, 0.46), 43 - 18 * ease(pause))
        base.pipe([(11, 16), tip], 2, OCHRE)
        grip(base)
        base.disc(*tip, 6, INK)
        base.disc(*tip, 5, LIGHT if reply < 0.29 else SHADE)
        burst(dst, *base.point(*tip), h * 0.6, ease(reply, 0.29, 0.44))
    elif n == 96:
        spread = 4 + 33 * ease(line, 0.18, 0.36) * reset + 3 * pulse(line, 0.29, 0.42)
        drop = ease(reply, 0.42, 0.54)
        if 0 < drop < 1:
            base.disc(49, 63 * (1 - drop * drop), 2, MINT)
        burst(dst, *base.point(49, 2), h * 0.42, ease(reply, 0.54, 0.62))
        base.pipe([(13, 15), (13, 83)], 2, GOLD)
        grip(base)
        for i, color in enumerate((RED, LIGHT, RED, LIGHT)):
            a = 13 + (i / 2 - 1) * spread
            rim = 37 + spread * 0.77
            base.panel([(13, 81), (a, rim), (a + spread / 2, rim)], color)
    return hit.centerx, min(hit.top, round(floor - h * 1.65))
