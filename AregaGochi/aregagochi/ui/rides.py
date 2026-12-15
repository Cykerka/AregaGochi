"""Vehicles use one local grid. The driver's feet and the tyres share a baseline."""

from math import cos, pi, sin

import pygame

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, burst, ease


class Vehicle:
    def __init__(self, dst, x, floor, side, size):
        self.dst, self.x, self.y, self.side = dst, x, floor, side
        self.unit = size / 52

    def point(self, x, y):
        return round(self.x + self.side * x * self.unit), round(self.y - y * self.unit)

    def disc(self, x, y, r, color):
        pygame.draw.circle(self.dst, color, self.point(x, y), max(1, round(r * self.unit)))

    def pipe(self, points, width, color):
        path = [self.point(*p) for p in points]
        for w, c in ((width + 2, INK), (width, color)):
            pygame.draw.lines(self.dst, c, False, path, max(1, round(self.unit * w)))

    def panel(self, points, color):
        path = [self.point(*p) for p in points]
        pygame.draw.polygon(self.dst, color, path)
        pygame.draw.lines(self.dst, INK, True, path, max(1, round(self.unit * 1.5)))

    def wheel(self, x, r, color):
        angle = self.side * self.x / (self.unit * r)
        for ratio, c in ((1, INK), (0.76, SHADE), (0.5, color)):
            self.disc(x, r, r * ratio, c)
        self.disc(x + 0.28 * r * sin(angle), r + 0.28 * r * cos(angle), 0.18 * r, LIGHT)
        if r >= 8:
            for i in range(8):
                a = angle + i * pi / 4
                self.disc(x + 0.88 * r * sin(a), r + 0.88 * r * cos(a), 0.13 * r, INK)

    def deck(self, scooter):
        self.wheel(-15, 4, RED)
        self.wheel(17, 4, RED)
        if scooter:
            self.pipe([(-18, 6), (-14, 5), (13, 5), (18, 13), (20, 28)], 2, MINT)
            self.pipe([(15, 28), (24, 28)], 2, RED)
            self.pipe([(9, 23), (12, 25), (18, 28)], 4, SHADE)
            self.disc(18, 28, 3, INK)
            self.disc(18, 28, 2, "#f7b881")
        else:
            self.pipe([(-23, 10), (-18, 7), (18, 7), (23, 10)], 2, GOLD)

    def tractor(self, clock):
        self.pipe([(30, 23), (30, 39), (33, 39)], 3, SHADE)
        for i in range(3):
            t = (clock * 1.7 + i / 3) % 1
            self.disc(33 - 8 * t, 42 + 12 * t, 3 * (1 - t), LIGHT)
        self.panel(
            [(-23, 9), (-23, 25), (-8, 25), (0, 19), (13, 19), (13, 27), (36, 27), (40, 22), (40, 9)],
            "#459c76",
        )
        self.pipe([(15, 24), (35, 24)], 2, MINT)
        self.disc(37, 20, 2, GOLD)
        for j in range(3):
            self.pipe([(18 + j * 4, 20), (18 + j * 4, 15)], 1, SHADE)
        self.wheel(-14, 13, GOLD)
        self.wheel(31, 8, GOLD)

    def racer(self):
        self.pipe([(-24, 14), (-31, 25)], 4, RED)
        self.pipe([(-37, 25), (-24, 25)], 3, GOLD)
        self.panel(
            [(-32, 8), (-32, 20), (-16, 23), (-7, 16), (9, 16), (15, 22), (42, 13), (43, 7)], RED
        )
        self.pipe([(-25, 12), (16, 12), (37, 9)], 2, GOLD)
        self.disc(3, 14, 6, LIGHT)
        self.pipe([(1, 17), (5, 17), (3, 11)], 1, RED)
        self.wheel(-21, 10, LIGHT)
        self.wheel(30, 8, LIGHT)


def draw(dst, scene, d, n, home):
    side, floor = scene.facing, scene.y
    width, height = dst.get_size()
    h = min(scene.current_height(), height * 0.44, width * 0.22)
    line, pause, reply = [beat(d, i) for i in range(1, 4)]
    leaving = d.beats[d.index][0] == "exit"
    drive = ease(line, 0.05, 0.63 if n == 48 else 0.86)
    back = ease(reply, 0.22, 0.94)
    travel = width * 0.5
    x = scene.x + side * travel * (drive - back)
    driver = x
    y = floor - h * {45: 0.17, 46: 0.13, 47: 0.18, 48: 0.09}[n]
    angle, stride, face = scene.spin, 0.0, None
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {45: "auto", 46: "helmet", 47: "cowboy", 48: "glasses"}[n]
    # Turn the motor vehicles only once the first run has stopped.
    facing = -side if (n in (47, 48) and pause > 0.5) or leaving else side
    if n == 45:
        jump = sin(pi * ease(pause))
        y += h * (0.17 * ease(pause) - 0.51 * jump)
        angle += side * 22 * jump
        x += side * (
            h * 0.69 * ease(pause)
            + (width - home if side > 0 else home) * ease(reply, 0, 0.46)
            + travel * back
        )
        if leaving:
            x = width + 2 * h if side > 0 else -2 * h
        if pause:
            face = "surprised" if not back else "rage"
            stride = sin(scene.anim * 18) if 0 < back < 1 or leaving else 0
            facing = -side if reply > 0.22 else side
        burst(dst, driver, floor, h, ease(reply, 0, 0.1))
    elif n == 46:
        brake = sin(pi * ease(line, 0.74, 0.95))
        angle -= side * 21 * brake
        driver += side * h * 0.065 * brake
        face = "surprised" if brake > 0.3 else "rage" if reply and back < 1 else None
        burst(dst, x + side * 0.32 * h, floor, h, ease(line, 0.8, 0.99))
        if back or leaving:
            stride = sin(scene.anim * 14) if back < 1 or leaving else 0
    elif n == 47:
        y -= h * 0.018 * abs(sin(x / h * 18))
        # The furrow blooms one flower at a time, then gets harvested in reverse.
        for i in range(5):
            at = 0.08 + i * 0.14
            bloom = ease(drive - at, 0.14, 0.30) * (1 - ease(back, 1 - at - 0.24, 1 - at))
            if bloom:
                flower = Vehicle(dst, home + side * travel * at, floor, side, h * bloom)
                flower.pipe([(0, 0), (0, 11)], 1, MINT)
                flower.disc(0, 12, 4, LIGHT if i % 2 else RED)
                flower.disc(0, 12, 2, GOLD)
    else:
        skid = sin(pi * ease(line, 0.51, 0.76))
        angle += side * skid * 18
        face = "surprised" if skid > 0.35 else None
        burst(dst, x - side * 0.4 * h, floor, h, ease(line, 0.57, 0.78))
        # The missing ignition key catches up and bounces off his head.
        if pause and reply < 0.33:
            t = ease(pause)
            key = Vehicle(
                dst,
                x - side * h * 1.8 * (1 - t),
                floor - h * (0.42 + 0.78 * t + 0.42 * sin(pi * t)),
                side,
                h * (1 - ease(reply, 0.18, 0.33)),
            )
            key.pipe([(0, 0), (10, 0), (10, -3)], 2, GOLD)
            key.disc(0, 0, 5, INK)
            key.disc(0, 0, 4, GOLD)
            key.disc(0, 0, 2, INK)
            if t == 1:
                face = "blink" if reply < 0.08 else "rage"
    clip = dst.get_clip()
    if n >= 47:
        cabin = dst.get_rect()
        cabin.height = round(floor - h * 0.21)
        dst.set_clip(clip.clip(cabin))
    try:
        hit = draw_actor(
            dst,
            scene,
            driver,
            y,
            angle=angle,
            support="floor" if n==45 and pause else None,
            facing=facing,
            scale=h / scene.current_height(),
            stride=stride,
            outfit=outfit,
            expression=face,
            nod=sin(scene.anim * 3),
        )
        if n >= 47:
            hit = scene.stage_rect = hit.clip(cabin)
    finally:
        dst.set_clip(clip)
    vehicle = Vehicle(dst, x, floor, facing if n >= 47 else side, h)
    if n <= 46:
        vehicle.deck(n == 46)
    elif n == 47:
        vehicle.tractor(scene.anim)
    else:
        vehicle.racer()
    return hit.centerx, round(min(hit.top, floor - h * 1.48))
