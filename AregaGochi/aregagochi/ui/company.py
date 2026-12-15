"""The company in concert and on the athletics field. Directions follow the host."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.acrobats import arc, pulse, stars
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop
from aregagochi.ui.stunts import beat, burst, ease


def orchestra(p, player, tempo):
    if player == 0:
        # The first violin.
        p.pipe([(14, 31), (-22, 38)], 2, "#a76b32")
        p.disc(11, 30, 7, INK)
        p.disc(11, 30, 5, "#cc6b30")
        p.disc(4, 33, 4, GOLD)
        p.pipe([(8 + tempo * 5, 20 + tempo * 5), (-5 + tempo * 5, 48 + tempo * 5)], 1, LIGHT)
    elif player == 2:
        p.panel([(-14, 21), (14, 21), (13, 7), (-13, 7)], RED)
        p.pipe([(-15, 22), (15, 22)], 2, LIGHT)
        p.pipe([(-13, 8), (13, 8)], 1, GOLD)
        for side in [-1, 1]:
            p.pipe([(side * 15, 27), (side * 5, 29 + tempo * side * 7)], 1, GOLD)
    elif player == 3:
        for i in [-1, 1]:
            p.disc(i * (10 + tempo * 3), 22, 8, INK)
            p.disc(i * (10 + tempo * 3), 22, 6, GOLD)
            p.disc(i * (10 + tempo * 3), 22, 2, LIGHT)


def mirror_ball(dst, x, y, h, t):
    k = max(1, round(h / 60))
    r = round(h * 0.23)
    pygame.draw.line(dst, SHADE, (x, y - h * 0.48), (x, y), k)
    pygame.draw.circle(dst, INK, (x, y), r + 2 * k)
    pygame.draw.circle(dst, "#67579d", (x, y), r)
    for j in range(-2, 3):
        for i in range(7):
            a = t * 2 + i * 2 * pi / 7
            if cos(a) < 0:
                continue
            size = max(1, round(0.32 * r * cos(a)))
            px = x + r * (0.85 - 0.08 * abs(j)) * sin(a)
            pygame.draw.rect(
                dst,
                (MINT, LIGHT, "#c0a2e8", GOLD)[(i + j) % 4],
                (px - size / 2, y + (j - 0.5) * r * 0.35, size, r * 0.28),
            )
    for i in range(5):
        a = t * 2 + i * 2 * pi / 5
        pos = (x + 0.41 * h * cos(a), y + 0.36 * h * sin(a))
        pygame.draw.circle(dst, LIGHT, pos, max(1, k - 1))


def score_ball(dst, x, y, h, spin):
    r = h * 0.13
    pygame.draw.circle(dst, INK, (x, y), round(r) + 2)
    pygame.draw.circle(dst, LIGHT, (x, y), round(r))
    for i in range(6):
        a = spin + i * 2 * pi / 5
        dx, dy = (0.82 * r * sin(a), 0.82 * r * cos(a)) if i < 5 else (0, 0)
        pygame.draw.circle(dst, INK, (x + dx, y + dy), max(1, round(r * 0.28)))


def rope(dst, start, end, h, side, dip, t):
    points = []
    for i in range(33):
        u = i / 32
        points.append(
            (start[0] * (1 - u) + end[0] * u, start[1] * (1 - u) + end[1] * u + h * dip * arc(u))
        )
    k = max(1, round(h / 60))
    for c, w in [(INK, 5), ("#c28141", 3)]:
        pygame.draw.lines(dst, c, False, points, w * k)
    for i in range(0, 32, 3):
        pygame.draw.line(dst, LIGHT, points[i], points[i + 1], k)
    x, y = points[16]
    flag = Prop(dst, x, y, side, h)
    flag.panel([(0, 0), (4, 0), (8 + 3 * sin(t * 8), -10), (1, -7)], RED)


def draw(dst, scene, d, n, home):
    width, height = dst.get_size()
    h = min(scene.current_height(), height * 0.38, width * 0.183)
    side = scene.facing
    y = scene.y
    x = scene.x
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    leaving = beat(d, len(d.beats) - 1)
    t = scene.anim
    count = min(4, d.settings["clones"])
    actor_scale = h / scene.current_height()
    spacing = h * 0.69
    suit = d.settings["costume"]
    if suit == "auto":
        suit = "tie" if n in (78, 80, 81) else "glasses" if n == 79 else d.costume
    stride = sin(t * 15) if enter < 1 or leaving else 0
    facing = -side if leaving else side
    angle = scene.spin
    face = None
    sx, sy = x, y
    group = ease(enter) * (1 - ease(leaving))
    rhythm = (line + pause * 0.15 + reply) * pi * 8
    if n == 78:
        angle += side * 9 * sin(rhythm) * group
        face = "rage" if reply > 0.25 and reply < 0.68 else None
    elif n == 79:
        mirror_ball(dst, home + side * h * 1.84, y - h * (1.22 + (height / h + .5) * (1 - group)), h, t)
        angle += side * 14 * sin(rhythm) * group
        if group == 1:
            stride = sin(rhythm * 2)
            sy -= h * 0.14 * abs(sin(rhythm))
    elif n == 80:
        post = Prop(dst, home + side * h * 3.29, y + h * 1.4 * (1 - group), side, h)
        post.pipe([(0, 0), (0, 62)], 2, LIGHT)
        for col in range(4):
            for row in range(3):
                a = col * 5
                b = 62 - row * 5
                pygame.draw.polygon(
                    dst,
                    INK if (row + col) % 2 else LIGHT,
                    [
                        post.point(a, b),
                        post.point(a + 5, b),
                        post.point(a + 5, b - 5),
                        post.point(a, b - 5),
                    ],
                )
        # The starter steals the finish line by sliding his camera down the track.
        face = "surprised" if pause and reply < 0.55 else None
    elif n == 81:
        jump = arc(ease(pause))
        sy -= jump * 0.67 * h
        angle += side * jump * 14
        face = "surprised" if jump > 0.5 else None
    elif n == 82:
        tension = ease(line, 0.03, 0.34) * (1 - ease(pause, 0.09, 0.54))
        slip = ease(pause, 0.12, 0.85) * (1 - ease(reply, 0.3, 0.55))
        sx -= side * h * (0.19 * tension + 0.31 * slip)
        angle += side * (tension * (18 + 4 * sin(t * 8)) + 84 * slip)
        face = "rage" if tension else "surprised" if slip else None
    else:
        kick = pulse(line, 0.11, 0.28)
        recoil = pulse(pause, 0.68, 1)
        angle += side * (17 * kick + 23 * recoil)
        stride = kick or stride
        face = "blink" if recoil else "rage" if pause == 1 and reply < 0.47 else None
        goal = Prop(dst, home + side * h * 3.45, y + h * 1.2 * (1 - group), side, h)
        for i in range(5):
            goal.pipe([(i * 3, 0), (i * 3, 42)], 0.45, SHADE)
        for i in range(6):
            goal.pipe([(0, i * 8), (12, i * 8)], 0.45, SHADE)
        goal.pipe([(0, 0), (0, 43), (13, 43), (13, 0)], 2, LIGHT)
    team = []
    for i in range(count):
        arrival = ease(enter, i * 0.12, 0.62 + i * 0.12) * (1 - ease(leaving, 0, 0.74 + i * 0.08))
        cx = home + side * (h * 0.93 + i * spacing)
        cy = y + h * (1 - arrival)
        scale = 0.55
        tilt = 0
        step = 0
        look = -side
        suit_i = ("robe", "tie", "helmet", "glasses")[i]
        if n == 78:
            suit_i = ("tie", "sax", "game", "glasses")[i]
            cy -= abs(sin(rhythm + i)) * 0.035 * h
        elif n == 79:
            # The last dancer waits for everyone to stop, then performs the solo.
            if i == count - 1:
                move = ease(reply, 0.12, 0.21) * (1 - ease(reply, 0.77, 0.9))
                tilt = side * 360 * ease(reply, 0.26, 0.57)
            else:
                move = ease(line, 0, 0.1) * (1 - ease(reply, 0, 0.15))
            step = sin(rhythm + i * 0.9) * move
            cy -= h * 0.24 * abs(step)
            tilt += step * 18
        elif n == 80:
            run = ease(line, 0.1 + i * 0.05, 0.68 + i * 0.06)
            reverse = ease(reply, 0.23, 0.86)
            # Stagger runners vertically so a slow runner never hides another.
            cx = home + side * h * (0.61 + i * 0.26 + (2.86 - i * 0.48) * (run - reverse))
            cy -= h * (i % 2) * 0.33
            scale = 0.39
            if 0 < run - reverse < 1:
                step = sin(t * (18 + i))
                tilt = -side * 12
            look = -side if reverse else side
        elif n == 81:
            leap = arc(ease(line, 0.04 + i * 0.17, 0.29 + i * 0.17))
            cy -= h * 0.65 * leap
            tilt = side * leap * 24
        elif n == 82:
            shift = sin(t * 8) * 0.055 * tension + 0.18 * slip
            cx += side * h * (0.24 + shift)
            tilt = -side * (22 * tension + 81 * slip)
        elif n == 83:
            jump = arc(ease(line, 0.12 + i * 0.17, 0.39 + i * 0.17))
            cy -= h * 0.26 * jump
            tilt = -side * jump * 19
        team.append((cx, cy))
        draw_actor(
            dst,
            scene,
            cx,
            cy,
            scale=actor_scale * scale,
            clone=True,
            angle=tilt,
            outfit=suit_i,
            facing=look,
            stride=step,
            nod=sin(t * 3 + i),
            support="floor",
        )
        if n == 78:
            orchestra(Prop(dst, cx, cy, -side, h * scale), i, sin(rhythm * 2 + i))
    hit = draw_actor(
        dst,
        scene,
        sx,
        sy,
        scale=actor_scale,
        outfit=suit,
        facing=facing,
        angle=angle,
        expression=face,
        stride=stride,
        nod=sin(t * 3),
        support="floor",
    )
    hand = Prop(dst, sx, sy, side, h)
    if n == 78:
        hand.pipe([(11, 19), (20, 22), (29 + 4 * sin(rhythm), 40 + 10 * cos(rhythm))], 1, LIGHT)
        hand.disc(20, 22, 3, GOLD)
        if count and reply:
            # A lone cymbal arrives at the conductor after the final chord.
            fly = ease(reply, 0.12, 0.36)
            cy = sy - h * (0.51 + 0.53 * fly + 0.57 * arc(fly))
            cymbal = Prop(dst, sx + (team[-1][0] - sx) * (1 - fly), cy, side, h)
            cymbal.pipe([(-18, 0), (18, 0)], 3, GOLD)
            cymbal.disc(0, 2, 4, GOLD)
    elif n == 80:
        hand.panel([(9, 16), (24, 16), (24, 29), (9, 29)], SHADE)
        hand.disc(19, 23, 5, MINT)
        burst(dst, sx + side * 0.42 * h, sy - 0.45 * h, h, ease(pause))
    elif n == 81:
        # The medal is posted on a fishing line just out of reach.
        medal = Prop(
            dst,
            home + side * h * 2.05,
            y - h * (1.36 - 0.57 * ease(reply, 0.15, 0.47) + 1.7 * (1 - group)),
            side,
            h,
        )
        medal.pipe([(-6, 14), (0, 0), (6, 14)], 2, RED)
        medal.disc(0, 0, 7, INK)
        medal.disc(0, 0, 6, GOLD)
        medal.pipe([(0, 3), (0, -3)], 1, LIGHT)
    elif n == 82:
        end = team[-1] if team else (home + side * 2 * h, y)
        rope(
            dst,
            (sx + side * 0.23 * h, sy - h * (0.34 - 0.22 * slip)),
            (end[0], end[1] - h * (0.19 - 0.09 * slip)),
            h,
            side,
            0.06 * (1 - tension),
            t,
        )
        if slip > 0.92:
            stars(dst, hit, h, t)
    elif n == 83:
        forward = ease(line, 0.2, 0.94)
        rebound = ease(pause, 0, 0.78)
        drop = ease(reply, 0.05, 0.25)
        bx = sx + side * h * (0.41 + 2.93 * forward - 3.34 * rebound + 0.57 * drop)
        by = sy - h * (
            0.14
            + 0.75 * abs(sin(forward * pi * 2))
            + 0.98 * (rebound - drop)
            + 0.61 * arc(rebound)
            + 0.28 * arc(drop)
        )
        score_ball(dst, bx, by, h, (forward - rebound) * 4 * pi)
        if rebound == 1 and drop < 0.12:
            stars(dst, hit, h, t)
    return hit.centerx, round(min(hit.top, y - h * 1.68))
