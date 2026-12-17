"""Ten jobs, ten occupational hazards (121–130)."""
from math import cos, pi, sin

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop, box, glint, grip, lettering
from aregagochi.ui.stunts import beat, ease


def treasure(p, a, b, c):
    # A long till receipt slowly unrolls out of the treasure chest.
    rise = ease(a, .18, .7)
    box(p, 37, 0, 46, 22*rise, OCHRE)
    for x in (40, 76):
        box(p, x, 0, 4, 22*rise, GOLD)
    lid = ease(b)
    box(p, 36, 21*rise, 48, 9 + 13*lid, GOLD)
    box(p, 39, 23*rise, 42, 5 + 13*lid, SHADE)
    box(p, 56, 16*rise, 8, 10, GOLD)
    p.disc(60, 21*rise, 2, INK)
    if lid:
        for i in range(6):
            p.disc(44+6*i, 23*rise + 9*lid*abs(sin(i+9*c)), 4, GOLD)
        length = 13*lid + 28*ease(c, 0, .48)
        box(p, 49, 26, 22, length, LIGHT)
        for i in range(int(length//5)):
            p.pipe([(52, 29+i*5), (67-i%3*4, 29+i*5)], .7, SHADE)
    p.panel([(13, 17), (21, 38), (42, 31), (37, 11)], LIGHT)
    for sign in (-1, 1):
        p.pipe([(24, 24+4*sign), (32, 24-4*sign)], 1, RED)
    grip(p)


def duel(p, a, b, c):
    # Two spurs. The winner gets a taxi meter instead of a trophy.
    for x, sign in [(23, 1), (76, -1)]:
        x += sign*9*ease(b)
        r = 8 + 2*sin(a*13)
        p.panel([(x+cos(i*pi/8+b*4)*r*(1 if i%2 else .53),
                  9+sin(i*pi/8+b*4)*r*(1 if i%2 else .53)) for i in range(16)], GOLD)
        p.disc(x, 9, 3, INK)
    if b:
        y = 10 + 21*ease(b) + 2*sin(c*15)
        box(p, 28, y, 44, 16, GOLD)
        lettering(p, 'ТАКСИ', 50, y+8, 36, 9)


def shield(p, a, b, c):
    bounce = ease(b)
    x = 24 - 6*sin(pi*bounce)
    p.panel([(x-13, 36), (x+12, 36), (x+10, 13), (x, 4), (x-11, 13)], SHADE)
    p.pipe([(x, 12), (x, 32)], 3, GOLD)
    p.pipe([(x-7, 25), (x+7, 25)], 3, GOLD)
    # A bouncing stone ricochets and dismantles the battlements.
    fall = ease(c, .15, .6)
    for i in range(4):
        box(p, 81+9*i, 0, 10, 50-26*fall, SHADE)
        box(p, 80+10*i+7*fall*(i-2), 49-45*fall, 7, 8, LIGHT)
    travel = ease(a, .54, 1)
    p.disc(84-42*travel+46*bounce, 45-23*travel+25*bounce+14*sin(pi*bounce)-37*fall, 6, INK)
    glint(p, x+14, 23, 13*sin(pi*bounce), GOLD)


def conjure(p, a, b, c):
    tip = 19+14*sin(pi*a)
    p.pipe([(13,17), (tip,42)], 3, GOLD)
    glint(p, tip, 42, 6+3*sin(a*27), LIGHT)
    grip(p)
    box(p, 41, 0, 35, 16, SHADE)
    box(p, 36, 16, 45, 5, INK)
    for i in range(9):
        fog = ease(9*b+4*c, i, i+2)
        if fog:
            x = 58+sin(i*5)*fog*23+21*c
            y = 20+fog*(5+i*3)+c*16
            p.disc(x, y, 10*fog, '#afa2d8')
            p.disc(x-1, y+2, 8*fog, LIGHT)
    if c > .28:
        lettering(p, 'КХЕ', 74, 48, 24, 12)


def experiment(p, a, b, c):
    p.panel([(48, 37), (60, 37), (60, 27), (75, 4), (34, 4), (48, 27)], LIGHT)
    p.panel([(38, 6), (70, 6), (60, 20), (47, 20)], MINT if b else RED)
    x, y = 24+19*ease(a, .14, .52), 30+17*ease(a, .14, .52)
    p.pipe([(13,17), (x, y)], 5, MINT)
    p.pipe([(x, y), (x+10, y-4)], 3, LIGHT)
    grip(p)
    if .52 < a < 1:
        p.pipe([(53, 44), (53, 18)], 2, MINT)
    if b:
        for i in range(8):
            f = (b+i*.12+c*2)%1
            p.disc(54+19*sin(i*2)*f, 18+46*f, 5-3*f, MINT)


def thermometer(p, a, b, c):
    box(p, 48, 4, 45, 42, SHADE)
    p.disc(70, 25, 18, INK)
    for i in range(4):
        angle = i*pi/2+21*a+7*b+2*c
        p.pipe([(70, 25), (70+13*cos(angle), 25+13*sin(angle))], 5, MINT)
    p.pipe([(13, 17), (54, 21)], 8, LIGHT)
    p.pipe([(14, 17), (18+35*ease(a), 17+4*ease(a))], 3, RED)
    grip(p)
    if b:
        box(p, 29, 31, 36, 17, LIGHT)
        lettering(p, str(round(36+60*ease(b)))+'°', 47, 40, 24, 10, RED)


def sandwich(p, a, b, c):
    # Rotate about the bread's centre. The butter ends up on the floor.
    fly = ease(a, .57, 1)
    flip = fly*.58 + .42*ease(b)
    x = 34+43*flip
    y = 22+41*sin(flip*pi)-16*flip
    p.pipe([(13,17), (48, 16+6*sin(pi*fly))], 3, SHADE)
    grip(p)
    def corner(u, v):
        return (x+u*cos(pi*flip)-v*sin(pi*flip), y+u*sin(pi*flip)+v*cos(pi*flip))
    for width, lo, hi, color in ((14,-4,3,OCHRE), (11,3,6,GOLD)):
        p.panel([corner(-width,lo), corner(width,lo), corner(width,hi), corner(-width,hi)], color)
    if c:
        for i in (-1,1):
            p.disc(x+i*(15+12*ease(c,0,.27)), 2+11*sin(pi*ease(c,0,.27)), 3, GOLD)


def board(p, a, b, c):
    box(p, 29, 0, 92, 17, OCHRE)
    box(p, 24, 16, 101, 5, GOLD)
    for x in (66, 111):
        box(p, x, 20, 12, 9, LIGHT)
        p.pipe([(x+12,22), (x+16,24), (x+12,28)], 1, LIGHT)
    p.pipe([(13,17), (32+24*ease(a), 38+11*sin(5*b))], 2, RED)
    grip(p)


def laptop(p, a, b, c):
    box(p, 31, 9, 57, 39, SHADE)
    box(p, 34, 12, 51, 33, INK)
    box(p, 16, 4, 73, 6, LIGHT)
    lettering(p, 'BUG' if b else '> _', 60, 29, 25, 12, RED if b else MINT)
    p.pipe([(13,17), (29, 11+3*abs(sin(42*a)))], 4, OCHRE)
    if b:
        x, y = 60-30*ease(c,0,.62), 30+23*sin(pi*ease(c,0,.62))+15*b
        for i in (-1, 1):
            for j in (-1, 0, 1):
                p.pipe([(x, y+j*3), (x+10*i, y+j*5+2*sin(c*27))], 1, INK)
        p.disc(x, y, 8, INK)
        p.disc(x, y-1, 6, RED)
        p.disc(x-3, y+4, 2, LIGHT)
        p.disc(x+3, y+4, 2, LIGHT)


def inspection(p, a, b, c):
    # The small warning sign catches the falling brick.
    box(p, 50, 0, 6, 26, SHADE)
    p.panel([(27, 19), (53, 57-12*b), (79, 19)], GOLD)
    lettering(p, '!', 53, 31, 6, 16, INK)
    y = 66 - 9*ease(a,.74,1)-12*b+14*sin(pi*ease(c,0,.27))-40*ease(c,.28,.64)
    box(p, 42+43*ease(c,0,.64), y, 22, 9, RED)


JOBS = (treasure, duel, shield, conjure, experiment, thermometer, sandwich, board, laptop, inspection)
CLOTHES = ('pirate', 'cowboy', 'helmet', 'wizard', 'glasses', 'doctor', 'chef', 'tie', 'glasses', 'helmet')


def draw(dst, scene, d, n, home):
    w, height = dst.get_size()
    h = min(scene.current_height(), w*.19, height*.34)
    scale = h/scene.current_height()
    side = scene.facing
    a, b, c = (beat(d, i) for i in (1, 2, 3))
    moving = d.beats[d.index][0] in ('enter', 'exit')
    outfit = d.settings['costume']
    if outfit == 'auto':
        outfit = CLOTHES[n-121]
    p = Prop(dst, scene.x, scene.y, side, h)
    if not moving and n in (122, 125, 128):
        for i in range(min(1 if n == 122 else 2, d.settings['clones'])):
            emerge = ease(b+c, i*.55, i*.55+.5) if n == 125 else ease(a, 0, .33)
            if emerge:
                x = {122: 100, 125: 94+i*34, 128: 53+i*45}[n]
                draw_actor(dst, scene, *p.point(x, 0), clone=True, scale=.79*scale*emerge,
                           outfit=outfit, facing=-side, support='floor', nod=2*sin(11*c+i))
    recoil = sin(pi*b) if n in (123, 125, 126, 129, 130) else 0
    hit = draw_actor(dst, scene, scene.x, scene.y, support='floor', outfit=outfit,
                     facing=-side if d.beats[d.index][0] == 'exit' else side,
                     scale=scale, stride=sin(scene.anim*14) if moving else 0,
                     angle=scene.spin+side*14*recoil, startled=recoil>.35, nod=sin(a*11))
    if not moving:
        JOBS[n-121](p, a, b, c)
    return hit.centerx, min(hit.top, round(scene.y-h*1.55))
