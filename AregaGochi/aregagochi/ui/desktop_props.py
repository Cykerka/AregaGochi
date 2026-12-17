"""Tiny painted windows, messages and a hand-operated drawing tablet."""
from math import pi, sin


from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE
from aregagochi.ui.props import box, glint, grip, lettering
from aregagochi.ui.stunts import ease

BLUE = "#3364cd"


def window(p, x, y, w, h, color):
    box(p, x+2, y-2, w, h, INK)
    box(p, x, y, w, h, color)
    box(p, x, y+h-10, w, 10, BLUE)
    # These marks are purely theatrical. They never add a clickable control.
    for i, tint in enumerate((RED, GOLD, MINT)):
        p.disc(x+5+5*i, y+h-5, 2, tint)


def banner(p, t, u):
    window(p, 27, 5, 87, 54, "#ffe58e")
    lettering(p, "INTERNET 2003", 80, 54, 44, 5, LIGHT)
    lettering(p, "ТЫ — 1 000 000-й!", 71, 41, 74, 8, RED)
    lettering(p, "ЗАБЕРИ МОДЕМ", 71, 31, 68, 7)
    glint(p, 33, 31, 4+sin(t*4), RED)
    glint(p, 109, 31, 4-sin(t*4), RED)
    # The close button jumps to the opposite side whenever the arrow approaches.
    chase = 3*u
    turn = int(chase)
    start = 42 if turn%2 == 0 else 99
    target = 141-start
    box(p, target-10, 10, 20, 14, RED)
    lettering(p, "X", target, 17, 8, 8, LIGHT)
    lettering(p, "14.4k", 70, 17, 22, 6, BLUE)
    f = ease(chase-turn, 0, .9)
    x, y = start+(target-start)*f, 15 + 6*sin(f*pi)
    p.panel([(x, y), (x, y-12), (x+3, y-10), (x+6, y-14),
             (x+9, y-12), (x+6, y-8), (x+10, y-8)], LIGHT)


def tabs(p, t, u):
    for i in range(7):
        f = ease(u, i*.08, i*.08+.085)
        if not f:
            continue
        crash = ease(u, .62+i*.035, .74+i*.035)
        a = 24 + 7*i + 4*sin(pi*f) - 5*crash
        b = 4 + (1-crash)*6*i + 6*sin(pi*f)
        window(p, a, b, 44, 28, LIGHT)
        lettering(p, "ЕЩЁ?" if i == 6 else "+" + str(2**i), a+22, b+9, 21, 8, RED)
    grip(p)


def console(p, t, u):
    window(p, 25, 5, 73, 50, INK)
    lettering(p, ">_", 86, 50, 13, 6, LIGHT)
    # Build output advances one row at a time. The last line always lies.
    for i in range(3):
        progress = ease(u, .02 + i*.12, .17+i*.12)
        y = 38 - 7*i
        if progress:
            p.pipe([(30, y), (30+progress*(29+11*i), y)], 2, MINT)
        if progress == 1:
            p.disc(91, y, 2, RED if i == 2 else MINT)
    if u > .48:
        lettering(p, "ОШИБОК: -1", 62, 14, 54, 7, GOLD)
    elif int(3*t) % 2:
        box(p, 31, 11, 5, 7, LIGHT)


def chat(p, t, u):
    for i, color in enumerate((LIGHT, MINT, LIGHT)):
        f = ease(u, .16*i, .16*i+.13)
        if not f:
            continue
        x = 24 + (9 if i%2 else 0) + 5*(1-f)
        y = 8 + 18*i + 3*sin(pi*f)
        p.panel([(x, y), (x, y+14), (x+43, y+14), (x+43, y), (x+10, y), (x+4, y-4),
                 (x+5, y)], color)
        if u < .63 or i == 2:
            for j in range(3):
                p.disc(x+12+10*j, y+7+2*sin(t*7+j), 2, INK)
        else:
            lettering(p, "ОК" if not i else "А?", x+22, y+7, 14, 7)
    if u > .57:
        a, b = 83, 16+9*sin(5*t)
        p.panel([(a, b), (a+22, b+10), (a+11, b-9), (a+7, b-2)], BLUE)
        p.pipe([(a+7, b-2), (a+15, b+5)], 1, LIGHT)


def files(p, t, u):
    box(p, 32, 0, 38, 32, OCHRE)
    box(p, 32, 27, 18, 10, GOLD)
    for i in range(4):
        f = (u*1.4+i/4) % 1
        x = 51 + (13*i-19.5)*sin(f*pi)
        y = 7 + 29*sin(f*pi)
        box(p, x-10, y, 20, 26, LIGHT)
        p.panel([(x+3, y+26), (x+3, y+19), (x+10, y+19)], GOLD)
        for j in range(3):
            p.pipe([(x-6, y+15-j*4), (x+5, y+15-j*4)], 1, "#a9abc7")
    p.panel([(32, 0), (27, 24), (75, 24), (70, 0)], GOLD)
    lettering(p, "ФИНАЛ 8", 51, 12, 32, 7)


def paint(p, t, u):
    # A path is shared by the brush tip and the wet paint.
    p.pipe([(31, 0), (55, 54), (79, 0)], 3, OCHRE)
    box(p, 29, 11, 52, 45, LIGHT)
    stroke = [(42, 37), (42, 46), (49, 40), (61, 40), (68, 46), (68, 37),
              (70, 29), (62, 23), (48, 23), (40, 29), (42, 37)]
    progress = ease(u, .04, .61)*(len(stroke)-1)
    i = min(len(stroke)-2, int(progress))
    a, b = stroke[i]
    dx, dy = stroke[i+1]
    tip = a+(dx-a)*(progress-i), b+(dy-b)*(progress-i)
    p.pipe(stroke[:i+1] + [tip], 1, RED)
    if u > .62:
        for side in (-1, 1):
            p.disc(55+side*5, 33, 2, INK)
            p.pipe([(55, 30), (55+side*3, 28)], 1, RED)
        glint(p, 74, 48, 4+sin(t*7), GOLD)
    tx, ty = tip
    p.pipe([(13, 17), (tx-4, ty-3)], 2, OCHRE)
    p.panel([(tx-6, ty), tip, (tx-3, ty-6)], RED)
    grip(p)
