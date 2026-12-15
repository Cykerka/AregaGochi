"""Floor acts. The director controls pacing, the pose controls contact with the set."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, burst, ease

NUMBERS = {41, 42, 43, 44, 49, 50, 51, 52, 53}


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


def magnet(dst, x, y, side, h, charge):
    k = max(1, round(h / 52))

    def at(u, v):
        return (round(x + side * u * h / 52), round(y - v * h / 52))

    path = [at(-13, 6), at(1, 6), at(7, 4), at(9, 0), at(7, -4), at(1, -6), at(-13, -6)]
    for color, width in [(INK, 9), (RED, 6)]:
        pygame.draw.lines(dst, color, False, path, width * k)
    for sign in (-1, 1):
        pygame.draw.line(dst, LIGHT, at(-13, sign * 6), at(-8, sign * 6), k * 6)
        if charge:
            bolt = [at(-17, sign * 7), at(-22, sign * 10), at(-21, sign * 5), at(-27, sign * 7)]
            pygame.draw.lines(dst, GOLD, False, bolt, k * 2)


def coil(dst, x, y, h, length):
    k = max(1, round(h / 52))
    pts = [(x + 0.21 * h * sin(pi * i / 6), y - length * i / 60) for i in range(61)]
    for color, r in [(INK, 5), (GOLD, 3), (LIGHT, 1)]:
        pygame.draw.lines(dst, color, False, pts, r * k)
    for height in [y, y - length]:
        for color, r in [(INK, 6), (RED, 3)]:
            pygame.draw.line(dst, color, (x - 0.32 * h, height), (x + 0.32 * h, height), r * k)


def feather(dst, x, y, h, a):
    k = max(1, round(h / 52))

    def point(u, v):
        return (x + (u * cos(a) + v * sin(a)) * h / 52, y + (v * cos(a) - u * sin(a)) * h / 52)

    pts = [
        point(*p)
        for p in [(0, -13), (5, -7), (5, -4), (2, -2), (5, -2), (4, 4), (0, 8), (-5, 1), (-5, -6)]
    ]
    pygame.draw.polygon(dst, LIGHT, pts)
    pygame.draw.lines(dst, INK, True, pts, k)
    pygame.draw.line(dst, OCHRE, point(0, -8), point(0, 12), k)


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
    support = "floor"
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
    elif n == 50:
        # The magnet wins the tug of war, then follows his hard hat home.
        if d.settings["costume"] == "auto":
            outfit = "helmet"
        pull = ease(first, 0.37, 0.82) ** 2
        back = ease(reply, 0.35, 0.89)
        struggle = pulse(first, 0.15, 0.65)
        x += side * travel * pull * (1 - back)
        angle -= side * (struggle * 19 + 17 * pulse(first, 0.75, 0.94))
        stride = sin(scene.anim * 24) if 0.12 < first < 0.8 or 0 < back < 1 else stride
        face = "rage" if struggle else "surprised" if pull > 0.9 and back < 0.25 else None
        mx = home + side * (travel * (1 - back) + 0.56 * h)
        my = floor - h * (0.92 + 0.52 * arc(back))
        magnet(dst, mx + scene.x - home, my, side, h, 0 < first < 0.8 and int(scene.anim * 8) % 2)
        burst(dst, x + side * h * 0.32, floor - h * 0.92, h, ease(first, 0.82, 0.98))
    elif n == 51:
        # A feather suddenly becomes heavier than the actor.
        drift = ease(first, 0.16, 0.69) * (1 - ease(reply, 0.35, 0.54))
        x += side * travel * 0.51 * drift
        y -= h * drift * (0.78 + 0.075 * sin(scene.anim * 4))
        angle += side * drift * (17 + 9 * sin(scene.anim * 3))
        stride = drift * sin(scene.anim * 5) if drift else stride
        face = "surprised" if drift > 0.7 else None
        fall = ease(first, 0.2, 0.97)
        feather(
            dst,
            home + side * h * (1.65 + 0.27 * sin(4 * pi * fall)),
            floor - h * (0.21 + 1.75 * (1 - fall)),
            h,
            1.3 * sin(fall * pi * 3.5),
        )
        squash = 0.22 * pulse(reply, 0.51, 0.61)
        burst(dst, x, floor, h, ease(reply, 0.54, 0.66))
    elif n == 52:
        # Enter from the top corner, pace upside down, lose adhesion in the pause.
        tumble = ease(pause, 0.03, 0.98)
        walk = ease(first, 0.09, 0.82)
        back = ease(reply, 0.35, 0.93)
        x += side * travel * walk * (1 - back)
        if tumble == 0:
            support = "ceiling"
            y = 3
            angle += 180
            if 0 < walk < 1:
                stride = sin(scene.anim * 14)
            face = "surprised" if first > 0.85 else None
        else:
            y = h + (floor - h) * tumble * tumble
            angle += 180 * (1 - tumble)
            face = "surprised" if tumble < 1 else "blink" if reply < 0.08 else None
            squash = 0.23 * pulse(reply, 0, 0.10)
            burst(dst, x, floor, h, ease(reply, 0, 0.12))
            if 0 < back < 1:
                facing = -side
                stride = sin(scene.anim * 15)
    elif n == 53:
        # Wind up, pop clear of the spring, land, then get bounced a second time.
        wind = ease(first, 0.06, 0.89) * (1 - ease(pause, 0, 0.23))
        launch = arc(ease(pause, 0.14, 1))
        echo = arc(ease(reply, 0.01, 0.26))
        resting = ease(enter, 0.54, 1) * (1 - ease(leave, 0, 0.46))
        length = h * (0.4 - 0.29 * wind + 0.18 * launch + 0.08 * echo)
        coil(dst, home, floor - 3, h, length)
        y -= (length + h * (0.06 + 0.79 * launch + 0.32 * echo) + 3) * resting
        squash = 0.19 * wind
        angle += side * (10 * wind - 22 * launch + 10 * echo)
        face = "rage" if wind > 0.6 else "surprised" if launch or echo else None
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
        support=support,
    )
    if dizzy:
        stars(dst, hit, h, scene.anim)
    return hit.centerx, round(
        min(
            hit.top - (0.3 * h if dizzy else 0),
            floor - h * (2.15 if n in (41, 42, 44) and not reply else 1.37),
        )
    )
