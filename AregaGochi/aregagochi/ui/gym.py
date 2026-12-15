"""Four exercises in misplaced confidence. All props share the actor's scale."""

from math import pi, sin

import pygame

from aregagochi.ui.acrobats import arc, pulse, stars
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, RED, SHADE, draw_actor
from aregagochi.ui.stunts import beat, burst, ease


def arm(dst, shoulder, hand, size, glove=False, shadow=False):
    k = max(1, round(size / 52))
    for color, width in ((INK, 8), (SHADE, 5)):
        pygame.draw.line(dst, color, shoulder, hand, width * k)
    if glove:
        for color, r in ((INK, 8), (SHADE if shadow else RED, 6)):
            pygame.draw.circle(dst, color, hand, r * k)
        pygame.draw.circle(dst, LIGHT, (hand[0] - 2 * k, hand[1] - 3 * k), k * 2)
        pygame.draw.circle(dst, INK, (hand[0], hand[1] + 5 * k), k * 3)
        pygame.draw.circle(dst, RED, (hand[0], hand[1] + 5 * k), k * 2)
    else:
        pygame.draw.circle(dst, INK, hand, 4 * k)
        pygame.draw.circle(dst, "#ffc38e", hand, 3 * k)


def spar(dst, scene, h, x, y, side, first, pause, reply, outfit, stride):
    # The shadow boxes one beat late, then ducks before the original can.
    lead = pulse(first, 0.12, 0.29) + pulse(first, 0.32, 0.46)
    echo = pulse(first, 0.2, 0.37) + pulse(first, 0.4, 0.54)
    duck = ease(first, 0.64, 0.81) * (1 - ease(pause, 0.06, 0.34))
    surprise = pulse(pause, 0.15, 0.66)
    recoil = pulse(pause, 0.35, 0.98)
    sx = x + side * h * 1.34
    hit = draw_actor(
        dst,
        scene,
        x - side * h * 0.18 * recoil,
        y,
        scale=h / scene.current_height(),
        outfit=outfit,
        facing=side,
        stride=stride,
        angle=side * (24 * recoil - 9 * lead + scene.spin * side),
        expression="blink" if recoil > 0.25 else "rage" if lead else None,
        support="floor",
    )
    # Tint only the partner: transparent pixels remain transparent on any desktop.
    shade = pygame.Surface((round(1.4 * h), round(1.48 * h)), pygame.SRCALPHA)
    draw_actor(
        shade,
        scene,
        shade.get_width() / 2,
        shade.get_height(),
        scale=h / scene.current_height(),
        clone=True,
        facing=-side,
        stride=stride,
        angle=side * 9 * echo,
        squash=0.34 * duck,
        outfit=outfit,
        support="floor",
    )
    shade.fill((89, 99, 146), special_flags=pygame.BLEND_RGB_MULT)
    dst.blit(shade, shade.get_rect(midbottom=(round(sx), round(y))))
    arm(
        dst,
        (x + side * h * 0.18, y - h * 0.38),
        (x + side * h * (0.38 + 0.47 * lead), y - h * (0.47 + 0.15 * lead)),
        h,
        True,
    )
    arm(
        dst,
        (sx - side * h * 0.18, y - h * (0.38 - 0.1 * duck)),
        (
            sx - side * h * (0.38 + 0.42 * echo + 0.6 * surprise),
            y - h * (0.49 + 0.11 * echo + 0.23 * surprise - 0.18 * duck),
        ),
        h,
        True,
        True,
    )
    burst(dst, x + side * 0.37 * h, y - 0.65 * h, h, ease(pause, 0.37, 0.86))
    if pause == 1 and reply < 0.32:
        stars(dst, hit, h, scene.anim)
    return hit


def bell(dst, x, y, h):
    k = max(1, round(h / 52))
    pygame.draw.circle(dst, INK, (x, y - 0.37 * h), round(0.14 * h), k * 4)
    pygame.draw.circle(dst, SHADE, (x, y - 0.37 * h), round(0.12 * h), k * 2)
    for color, r in ((INK, 0.205), (SHADE, 0.173)):
        pygame.draw.circle(dst, color, (x, y - 0.21 * h), max(1, round(h * r)))
    pygame.draw.circle(dst, LIGHT, (x - h * 0.095, y - h * 0.28), k * 2)
    # Stencilled 32 kg, built in pixels so it scales with the weight.
    for j, digit in enumerate(("111001111001111", "111001111100111")):
        for i, bit in enumerate(digit):
            if bit == "1":
                pygame.draw.rect(
                    dst, GOLD, (x + (j * 4 + i % 3 - 3) * k, y - h * 0.21 + (i // 3 - 2) * k, k, k)
                )


def lift(dst, scene, d, h, x, y, side, first, pause, reply, outfit, stride):
    attempt = pulse(first, 0.06, 0.35) + pulse(first, 0.39, 0.82)
    shake = sin(scene.anim * 38) * attempt
    arrive = ease(first, 0.64, 0.98) * (1 - ease(reply, 0.76, 0.99))
    up = ease(pause, 0.14, 0.9) * (1 - ease(reply, 0.54, 0.75))
    bx = x + side * h * 0.66
    by = y - h * (0.018 * attempt + 0.51 * up)
    hit = draw_actor(
        dst,
        scene,
        x + h * 0.02 * shake,
        y,
        scale=h / scene.current_height(),
        facing=side,
        outfit=outfit,
        squash=attempt * 0.21,
        angle=scene.spin - side * (17 * attempt - 12 * up),
        expression="rage" if attempt > 0.2 else "surprised" if up else None,
        stride=stride,
        support="floor",
    )
    if attempt:
        arm(
            dst,
            (x + side * h * 0.2, y - 0.35 * h),
            (x + side * h * (0.31 + 0.35 * attempt), y - 0.44 * h),
            h,
        )
    if d.settings["clones"] and arrive:
        cx = bx + side * h * (0.38 + 1.1 * (1 - arrive))
        draw_actor(
            dst,
            scene,
            cx,
            y,
            clone=True,
            scale=0.52 * h / scene.current_height(),
            outfit="glasses",
            facing=-side,
            stride=sin(scene.anim * 16) if arrive < 1 else 0,
            alpha=round(255 * arrive),
        )
        if arrive == 1:
            # He balances the weight on one finger.
            arm(
                dst,
                (cx - side * 0.1 * h, y - 0.21 * h),
                (bx, by - (0.19 - 0.17 * up) * h),
                h * 0.57,
            )
    bell(dst, bx, by, h)
    if up > 0.2 and not d.settings["clones"]:
        # Manual preview with clones muted: reveal the hidden spring.
        from aregagochi.ui.acrobats import coil

        coil(dst, bx, y, h * 0.7, y - by)
    return hit


def belt(dst, x, y, h, offset):
    k = max(1, round(h / 52))
    bar = pygame.Rect(0, 0, round(h * 1.6), round(h * 0.19))
    bar.midbottom = round(x), round(y)
    pygame.draw.rect(dst, INK, bar, border_radius=5 * k)
    pygame.draw.rect(dst, SHADE, bar.inflate(-k * 3, -k * 3), border_radius=4 * k)
    for i in range(9):
        pos = bar.x + bar.w * (0.09 + 0.82 * ((i + offset) % 9) / 9)
        pygame.draw.line(dst, MINT, (pos, bar.y + k), (pos + 3 * k, bar.y + k), k * 2)
    for cx in (bar.left + 5 * k, bar.right - 5 * k):
        pygame.draw.circle(dst, GOLD, (cx, bar.centery), 3 * k)
        pygame.draw.circle(dst, INK, (cx, bar.centery), k)
    return bar.top


def draw(dst, scene, d, n, home):
    width, height = dst.get_size()
    h = min(scene.current_height(), width * 0.24, height * 0.4)
    side = scene.facing
    x, y = scene.x, scene.y
    enter, first, pause, reply = [beat(d, i) for i in range(4)]
    leave = beat(d, len(d.beats) - 1)
    outfit = d.settings["costume"] if d.settings["costume"] != "auto" else d.costume
    stride = sin(scene.anim * 15) if enter < 1 or leave else 0
    if n in (54, 55):
        x -= side * h * 1.38 * (1 - ease(enter) + ease(leave))
    if n == 54:
        hit = spar(dst, scene, h, x, y, side, first, pause, reply, outfit, stride)
    elif n == 55:
        hit = lift(dst, scene, d, h, x, y, side, first, pause, reply, outfit, stride)
    elif n == 56:
        accelerate = ease(first, 0, 0.42)
        launch = ease(pause, 0, 0.94)
        return_walk = ease(reply, 0.26, 0.83)
        run = accelerate * (1 - launch)
        speed = first * first * 23 + first * 5 + pause * 5
        track = home + side * 0.7 * h
        top = belt(dst, track, y, h, -side * speed)
        x += side * h * (0.76 * ease(enter, 0.51, 1) + 1.29 * launch) * (1 - return_walk)
        y -= (y - top) * ease(enter, 0.5, 0.92) * (1 - launch) + h * (
            0.53 * arc(launch) + 0.07 * run * abs(sin(pi * speed))
        )
        if first and not launch:
            stride = sin(pi * speed)
        if 0 < return_walk < 1:
            stride = sin(scene.anim * 14)
        hit = draw_actor(
            dst,
            scene,
            x,
            y,
            scale=h / scene.current_height(),
            outfit=outfit,
            facing=-side if return_walk or leave else side,
            stride=stride,
            angle=scene.spin - side * (run * 14 + 360 * launch),
            expression="surprised" if 0.1 < launch < 1 else "rage" if run > 0.7 else None,
            support="floor",
        )
        burst(dst, x, scene.y, h, ease(reply, 0, 0.15))
    else:
        glide = ease(first, 0, 0.9)
        brake = ease(pause)
        back = ease(reply, 0.12, 0.87)
        distance = width * 0.44
        k = max(1, round(h / 52))
        patch = pygame.Rect(
            min(home, home + side * distance) - h * 0.51, y - 0.095 * h, distance + 1.02 * h, 0.095 * h
        )
        pygame.draw.rect(dst, "#4396ce", patch, border_radius=2 * k)
        pygame.draw.rect(dst, "#b4f1ff", patch.inflate(-2 * k, -2 * k), border_radius=2 * k)
        for i in range(6):
            xx = patch.left + patch.w * (i + 0.5) / 6
            pygame.draw.line(dst, LIGHT, (xx, patch.top), (xx + 3 * k, patch.bottom - 2 * k), 2 * k)
        x += side * distance * (glide + 0.09 * arc(brake) - back)
        y -= 0.09 * h * ease(enter, 0.53, 1) * (1 - ease(leave, 0, 0.47))
        pose = sin(glide * 3 * pi) * 12
        hit = draw_actor(
            dst,
            scene,
            x,
            y,
            scale=h / scene.current_height(),
            outfit=outfit,
            facing=side,
            angle=scene.spin + side * (pose + 360 * brake - 25 * arc(back)),
            stride=sin(back * 18 * pi) if back else stride,
            expression="surprised" if brake and back < 1 else None,
            support="floor",
        )
        burst(dst, x, y, h, ease(pause, 0.1, 0.93))
    return hit.centerx, round(min(hit.top, y - 1.42 * h))
