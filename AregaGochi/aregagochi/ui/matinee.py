"""A pocket movie house, cinema snacks and a very small broadcast studio."""
from math import cos, pi, sin, tau

import pygame

from aregagochi.config import APP_TITLE
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE
from aregagochi.ui.props import box, glint, grip, lettering
from aregagochi.ui.stunts import ease


def premiere(p, t, u):
    """The curtains part, the house lights chase, then a fuse gives out."""
    dusk = "#554781"
    p.disc(69, 36, 36, INK)
    p.disc(69, 36, 34, dusk)
    p.disc(69, 33, 31, "#a25374")
    p.disc(69, 30, 27, "#e07764")
    p.disc(71, 51, 16, "#ffe29c")
    for i in range(9):
        angle = pi * (.06 + .11*i)
        glint(p, 69 + 29*cos(angle), 36 + 29*sin(angle), 1.7 + sin(5*t+i), LIGHT)
    # Three planes of the skyline, with a few lit windows.
    for i, h in enumerate((24, 37, 46, 29, 38, 35, 41, 29, 46, 37, 24)):
        x = 30 + i*7
        box(p, x, 4, 8, h, SHADE)
        p.disc(x+4, h+1, 1, GOLD)
    dark = u > .78
    for sign in (-1, 1):
        x = 69 + sign*44
        pan = 31 + 29*sin(t*1.9+sign*.7)
        if sign == 1:
            pan *= 1-ease(u, .75, .81)
        if sign == -1 or not dark:
            for w, color in ((8, "#ffdb8f"), (5, "#fff4ce")):
                tip = x - sign*pan
                pygame.draw.polygon(p.dst, color, [p.point(x, 10), p.point(tip-w, 72),
                                                    p.point(tip, 75), p.point(tip+w, 72)])
        else:
            glint(p, x, 19, 6 * (1-ease(u, .78, .87)), GOLD)
        box(p, x-7, 0, 14, 7, SHADE)
        p.disc(x, 9, 7, INK)
        p.disc(x, 9, 5, SHADE)
        p.disc(x-sign*pan/17, 11, 3, LIGHT if pan else RED)
    box(p, 32, 0, 74, 6, OCHRE)
    box(p, 35, 5, 68, 9, GOLD)
    box(p, 37, 12, 64, 36, GOLD)
    box(p, 40, 15, 58, 30, INK)
    # Gold extrusion, highlights and the little studio's real production budget.
    for y, color in ((35, OCHRE), (36, GOLD), (37, "#ffe4a7")):
        lettering(p, APP_TITLE.upper(), 69, y, 47, 12, color)
    lettering(p, "БЮДЖЕТ 3 Р" if dark else "СНИМАЕТ", 69, 22, 47, 6, LIGHT)
    for sign in (-1, 1):
        width = 29 - 26*ease(u, .04, .24)
        x = 69 + sign*30
        for i, color in enumerate(("#792847", RED, "#e7595d")):
            w = width*(1-i*.34)
            p.panel([(x, 46), (x-sign*w, 46), (x-sign*w*.76, 24),
                     (x-sign*w, 14), (x, 14)], color)
    for i in range(11):
        p.disc(39 + i*6, 9, 1.5, LIGHT if (int(7*t)+i)%3 == 0 else OCHRE)
    if not dark:
        glint(p, 47+44*ease(u, .24, .66), 42, 5*sin(pi*ease(u, .24, .66)), LIGHT)


def popcorn(p, t, u):
    x = 29
    for i in range(14):
        a = x + 5*(i%5-2) + 2*(i//5)
        b = 23 + (i//5)*3 + sin(i*17+t*5)
        p.disc(a, b, 4, INK)
        p.disc(a, b, 3, GOLD if i%3 else LIGHT)
    p.panel([(x-14, 24), (x+14, 24), (x+10, 2), (x-10, 2)], LIGHT)
    for i in (-1, 0, 1):
        pygame.draw.polygon(p.dst, RED, [p.point(x+10*i+j, 24 if abs(j)==2 else 3)
                                          for j in (-2, 2, 1, -1)])
    box(p, x-15, 22, 30, 4, RED)
    p.disc(x, 14, 7, INK)
    p.disc(x, 14, 6, GOLD)
    glint(p, x, 14, 6, RED)
    grip(p)
    for i in range(3):
        f = (t*.88 + i*.28) % 1
        a = x + (61 if i == 1 else -24)*f
        b = 28 + 36*4*f*(1-f) - (25 if i == 1 else 2)*f
        p.disc(a, b, 3, INK)
        p.disc(a, b, 2, LIGHT)
        p.disc(a+1, b+1, 1, GOLD)


def broadcast(p, t, u):
    box(p, 30, 0, 56, 13, SHADE)
    for i in range(12):
        h = 1 + 8*abs(sin(t*5 + i*.73) * cos(i+u*17))
        box(p, 33 + 4.3*i, 2, 3, h, MINT if h < 7 else RED)
    p.pipe([(80, 13), (62, 41), (36, 34)], 3, SHADE)
    for a, b in ((80, 13), (62, 41)):
        p.disc(a, b, 5, INK)
        p.disc(a, b, 3, GOLD)
    p.pipe([(33, 36), (33, 26)], 12, GOLD)
    for y in (26, 30, 34):
        p.pipe([(29, y), (36, y)], 1, SHADE)
    for i in range(3):
        p.disc(20+i*2, 29+4*i, 1.8+sin(t*14+i), GOLD)
    box(p, 39, 49, 53, 14, INK)
    box(p, 40, 50, 51, 12, RED if u < .75 else SHADE)
    lettering(p, "В ЭФИРЕ" if u < .75 else "Я МЬЮТ?", 65, 56, 43, 6, LIGHT)


def vinyl(p, t, u):
    box(p, 24, 1, 61, 48, SHADE)
    for radius, color in ((22, INK), (19, "#36304d"), (17, INK), (14, "#36304d"),
                          (12, INK), (8, RED), (2, LIGHT)):
        p.disc(49, 25, radius, color)
    a = 4*t + sin(24*t)*ease(u, .4, .5)*(1-ease(u, .63, .7))
    for offset in (0, pi):
        for i in range(3):
            b = a + offset + .085*i
            p.pipe([(49 + r*cos(b), 25 + r*sin(b)) for r in (11, 18)], 1, "#9293b6")
    p.disc(49+5*cos(a), 25+5*sin(a), 1.5, LIGHT)
    offset = 13*ease(u, .1, .22) - 13*ease(u, .8, .9)
    p.pipe([(78, 42), (76-offset/2, 26), (74-offset, 20)], 2, LIGHT)
    p.disc(78, 42, 4, INK)
    box(p, 70-offset, 17, 8, 5, GOLD)
    for i in range(3):
        f = (t*.7+i/3) % 1
        a, b = 33 + 19*i + 6*sin(f*tau), 51+15*f
        p.disc(a, b, 3, MINT)
        p.pipe([(a+2, b), (a+2, b+7), (a+5, b+6)], 1, MINT)
