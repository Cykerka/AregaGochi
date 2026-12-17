"""Original arcade props for short game launches and longer visits."""
from math import cos, pi, sin, tau

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, SKIN
from aregagochi.ui.props import box, glint, grip, lettering
from aregagochi.ui.stunts import burst, ease


def swing(u):
    """Two wind-ups, quick downstrokes and a moment to inspect the find."""
    return sum(ease(u, a, a+.17) - ease(u, a+.17, a+.23) for a in (.05, .34))


def mine(p, t, u):
    # The ore splits at the same moment that the point lands.
    crack = ease(u, .57, .66)
    for side in (-1, 1):
        x = 54 + side * 12 * crack
        end = x + side * 16
        h = 23 - 16*crack
        p.panel([(x, 0), (end, 0), (end, h), (x, h)], "#726e91" if side == -1 else SHADE)
        p.panel([(x, h), (end, h), (x, h+6), (x, h)], "#afa3bb")
        for dx, dy in ((3, 4), (9, 6), (5, 12), (11, 17)):
            p.disc(x + side*dx, dy*(1-.8*crack), 1.7, MINT)
    if .28 < u < .57:
        p.pipe([(54, 25), (50, 18), (58, 12), (54, 2)], 1, INK)
    for hit in (.28, .57):
        burst(p.dst, *p.point(48, 24), 29*p.unit, ease(u, hit, hit+.13))
    if crack:
        x, y = 54, 7 + 26*crack + 15*sin(pi*ease(u, .57, .81)) + sin(5*t)
        p.panel([(x-11, y+4), (x-6, y+10), (x+6, y+10), (x+11, y+4), (x, y-10)], MINT)
        p.panel([(x-5, y+4), (x, y+10), (x+5, y+4), (x, y-10)], "#8cffff")
        p.pipe([(x-11, y+4), (x+11, y+4)], 1, LIGHT)
        glint(p, x+8, y+8, 4+sin(t*9), LIGHT)
    a = .42 + 1.14*swing(u) + .41*crack

    def tool(r, d=0):
        return 13+r*cos(a)-d*sin(a), 17+r*sin(a)+d*cos(a)

    p.pipe([tool(-7), tool(32)], 3, OCHRE)
    head = [(26, -12), (29, -3), (29, 4), (25, 12), (31, 9),
            (34, 3), (34, -5), (31, -10)]
    p.panel([tool(r, d) for r, d in head], "#8fb4bd")
    p.pipe([tool(32, -6), tool(32, 5)], 1, LIGHT)
    p.disc(*tool(31), 2, GOLD)
    grip(p)


def monster(p, t, u):
    # A one-eyed spring onion with floppy leaves breaks out of its flowerpot.
    pop = ease(u, .19, .34) * (1-ease(u, .82, .94))
    lunge = sin(pi * ease(u, .41, .68))
    x = 63 - 26*lunge + 4*sin(5*t)*pop
    y = 10 + (32 + 4*sin(t*8) - 11*lunge)*pop
    if pop:
        coil = [(63+(x-63)*i/11 + (-1)**i*4, 8+(y-8)*i/11) for i in range(12)]
        p.pipe(coil, 2, MINT)
        for side in (-1, 1):
            p.panel([(x, y+8), (x+side*7, y+21), (x+side*15, y+23+3*sin(9*t)),
                     (x+side*11, y+16), (x+side*5, y+11)], MINT)
        for radius, color in ((15, INK), (13, "#9e66cf"), (10, LIGHT), (6, INK), (3, MINT)):
            p.disc(x-(3 if radius <= 6 else 0), y, pop*radius, color)
        p.disc(x-5, y+3, 2*pop, LIGHT)
        if lunge:
            glint(p, x-17, y+8, lunge*5, RED)
    p.panel([(45, 17), (81, 17), (76, 0), (50, 0)], OCHRE)
    box(p, 44, 14, 38, 7, GOLD)
    lettering(p, "?", 63, 7, 6, 8, LIGHT)
    burst(p.dst, *p.point(63, 22), 40*p.unit, ease(u, .21, .4))


def gamepad(p, t, u):
    box(p, 25, 18, 48, 18, SHADE)
    lettering(p, "COMBO" if u < .75 else "ПАУЗА", 49, 27, 38, 8, GOLD)
    burst(p.dst, *p.point(49, 39), p.unit*40, (1.6*t) % 1)
    # Two grips, a D-pad, and a frantic thumb pressing the face buttons.
    p.panel([(-17, 19), (-12, 23), (12, 23), (17, 19), (19, 7), (14, 5),
             (9, 11), (-9, 11), (-14, 5), (-19, 7)], SHADE)
    for side in (-1, 1):
        p.disc(15*side, 11, 4, INK)
        p.disc(15*side, 11, 3, SKIN)
    p.pipe([(-9, 13), (-9, 20)], 2, LIGHT)
    p.pipe([(-12, 17), (-6, 17)], 2, LIGHT)
    p.disc(8, 16, 2, RED)
    p.disc(12, 19, 2, MINT)
    p.disc(11+2*sin(t*16), 16+sin(t*16), 2, SKIN)


def rocket(p, t, u):
    lift = ease(u, .35, .77)
    x = 48 + sin(t*31)*(1-lift) + 29*lift
    y = 9 + 28*lift
    box(p, 26, 0, 45, 6, SHADE)
    if u > .27:
        for i in range(8):
            f = (2*t + i*.125) % 1
            p.disc(48 + (-1)**i*18*f, 6+f*5, 8*(1-f), "#cec9db")
        p.panel([(x-6, y), (x, y-6-15*lift), (x+6, y)], RED)
        p.disc(x, y-2, 4, GOLD)
    p.panel([(x-9, y), (x-9, y+22), (x, y+35), (x+9, y+22), (x+9, y)], LIGHT)
    p.panel([(x-9, y+22), (x, y+35), (x+9, y+22)], RED)
    for side in (-1, 1):
        p.panel([(x+side*9, y+11), (x+side*15, y), (x+side*9, y)], RED)
    p.disc(x, y+13, 7, INK)
    p.disc(x, y+13, 5, MINT)
    glint(p, x+2, y+15, 3, LIGHT)


def parcel(p, t, u):
    unbox = ease(u, .18, .37)
    box(p, 32, 0, 44, 27, RED)
    box(p, 51, 0, 6, 27, GOLD)
    for side in (-1, 1):
        p.pipe([(54, 27), (54+side*13, 35-9*unbox), (54+side*10, 29)], 2, GOLD)
    x, y = 54 + 43*unbox, 26 + 31*sin(pi*unbox) - 23*unbox
    box(p, x-24, y, 48, 6, GOLD)
    if unbox:
        y = 20 + 27*unbox + 3*sin(4*t)
        for i in range(3):
            burst(p.dst, *p.point(54, y), (19+i*8)*p.unit, (u*3+i/3) % 1)
        star = [(54 + r*cos(a), y + r*sin(a)) for i in range(10)
                for r, a in [(8 if i%2 else 16, pi/2 + i*tau/10 + sin(t)*.19)]]
        p.panel(star, GOLD)
        for sign in (-1, 1):
            p.disc(54+sign*4, y, 2, INK)
        glint(p, 61, y+6, 4, LIGHT)
