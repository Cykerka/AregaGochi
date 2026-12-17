"""Detectives, musicians and visitors from afar (131–140)."""
from math import cos, pi, sin, tau

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.desktop_props import paint
from aregagochi.ui.props import Prop, box, glint, grip, lettering
from aregagochi.ui.stunts import beat, burst, ease


def detective(p, line, reply, t):
    # Footprints lead back to the investigator's own shoe.
    for i in range(6):
        if line > .11*i:
            x, y = 91-i*13, 5+i%2*6
            box(p, x, y, 6, 3, OCHRE)
            p.disc(x+10, y+1, 2, OCHRE)
    reach = 1-ease(reply, .08, .53)
    x, y = 24+30*reach, 15+2*sin(6*t)
    p.pipe([(13, 17), (x, y)], 3, GOLD)
    p.disc(x, y, 14, INK)
    p.disc(x, y, 12, "#84cee0")
    p.pipe([(x-9, y+3), (x-4, y+8)], 2, LIGHT)
    box(p, x-7, y-4, 8, 6, OCHRE)
    p.disc(x+6, y-1, 3, OCHRE)
    grip(p)


def judge(p, line, pause, reply, t):
    box(p, 24, 1, 34, 6, OCHRE)
    kick = sin(pi*ease(reply, 0, .24))
    y = 22+9*kick
    p.disc(77, y, 21, INK)
    p.disc(77, y, 19, LIGHT)
    for i in range(12):
        a = i*tau/12
        p.disc(77+16*cos(a), y+16*sin(a), 1.5, INK)
    a = t*2 - reply*25
    p.pipe([(77, y+9), (77, y), (77+12*cos(a), y+12*sin(a))], 1, RED)
    lift = ease(line, .45, .99)*(1-ease(pause, .58, .99))
    x, y = 39-5*lift, 14+23*lift
    p.pipe([(13, 17), (x, y)], 3, OCHRE)
    box(p, x-5, y-7, 10, 14, OCHRE)
    box(p, x-6, y-2, 12, 4, GOLD)
    burst(p.dst, *p.point(x, 6), p.unit*37, ease(reply, 0, .15))
    grip(p)


def ticket(p, scene, scale, count, line, pause, reply, t):
    run = ease(line, .04, .78)
    x = 144-73*run
    if count:
        draw_actor(p.dst, scene, *p.point(x, 0), facing=-p.side, scale=scale*.66,
                   clone=True, stride=sin(t*12)*(1-ease(line, .76, .84)), startled=pause > .5)
    else:
        # A ticket for a single slow wheel when the troupe is off duty.
        p.disc(x, 13, 13, INK)
        p.disc(x, 13, 9, LIGHT)
        p.pipe([(x, 13), (x+9*cos(9*run), 13+9*sin(9*run))], 2, RED)
    x = 28+25*ease(reply, 0, .35)
    y = 17+9*sin(pi*reply)
    p.pipe([(13, 17), (26, 19)], 2, SHADE)
    box(p, x-10, y-11, 20, 22, LIGHT)
    lettering(p, "1 КМ/Ч", x, y+5, 16, 4)
    if pause > .45:
        p.disc(x, y-4, 5, RED)
        lettering(p, "!", x, y-4, 2, 6, LIGHT)
    grip(p)


def music(p, reply, t):
    # The last note grabs a coin and scampers away.
    for i in range(4):
        f = (.5*t+i/4) % 1
        if not i:
            f = .24 + .76*ease(reply, 0, .83)
        elif reply:
            continue
        x = 29 + 94*f
        y = 22 + 38*sin(pi*f) + 2*sin(7*t)
        p.disc(x, y, 4, INK)
        p.disc(x, y, 3, MINT)
        p.pipe([(x+3, y), (x+3, y+10), (x+8, y+8)], 2, MINT)
        if not i:
            p.disc(x, y-9, 6, INK)
            p.disc(x, y-9, 5, GOLD)
            lettering(p, "Р", x, y-9, 4, 6)


def alien(p, reply, t):
    cy = 44+3*sin(t*3)
    p.disc(60, cy+3, 13, INK)
    p.disc(60, cy+3, 11, MINT)
    p.panel([(34, cy), (86, cy), (78, cy-8), (42, cy-8)], SHADE)
    for i in range(5):
        p.disc(43+8*i, cy-3, 2, GOLD if i == int(t*8)%5 else RED)
    x = 60+12*sin(t*4)*(1-reply)
    for endpoint in (54, 66):
        p.pipe([(endpoint, cy-9), (x, 16+9*reply)], 1, MINT)
    y = 1+9*ease(reply, .07, .55)
    p.pipe([(69, y+12), (76, y+10), (76, y+5), (69, y+4)], 2, LIGHT)
    box(p, 50, y, 20, 16, LIGHT)
    box(p, 51, y+13, 18, 3, OCHRE)
    if reply:
        for i in (-1, 1):
            p.disc(60+4*i, y+7, 2, INK)


def vampire(p, reply, t):
    box(p, 34, 0, 52, 5, SHADE)
    box(p, 36, 5, 48, 32, LIGHT if reply else SHADE)
    if reply:
        p.disc(60, 21, 9, GOLD)
        for i in range(8):
            a = i*tau/8 + t
            glint(p, 60+12*cos(a), 21+12*sin(a), 3, OCHRE)
    else:
        p.disc(60, 21, 10, LIGHT)
        p.disc(64, 24, 9, SHADE)
    for i in range(3):
        x = 28 + 21*i
        y = 46 + 8*sin(i+t*3) + 8*reply
        for sign in (-1, 1):
            p.panel([(x, y), (x+11*sign, y+5*sin(t*11)), (x+5*sign, y-4)], SHADE)
        p.disc(x, y, 3, INK)
        p.disc(x, y, 1, RED)


def memory(p, reply, t):
    for i in range(2):
        take = ease(reply, .12 + i*.28, .42 + i*.28)
        x = 72-36*take
        y = 4+i*15+5*take+9*sin(pi*take)
        box(p, x-21, y, 42, 13, MINT)
        for j in range(5):
            box(p, x-18+8*j, y+4, 5, 6, SHADE)
            p.disc(x-16+8*j, y+1, 1, GOLD)
        glint(p, x+14, y+11, 3+sin(t*5), LIGHT)
    grip(p)


def santa(p, scene, scale, count, reply, t):
    for i in range(max(1, min(3, count))):
        x = 55+i*35
        give = ease(reply, .04+i*.24, .38+i*.24)
        if count:
            draw_actor(p.dst, scene, *p.point(x, 0), facing=-p.side, clone=True,
                       scale=scale*.55, outfit="night", nod=sin(t*4+i), startled=give > .95)
        a, b = 27+(x-27)*give, 4+i*14*(1-give)+34*sin(pi*give)
        box(p, a-10, b, 20, 12, (RED, MINT, GOLD)[i])
        box(p, a-2, b, 4, 12, LIGHT)
        open_lid = ease(give, .82, 1)
        p.pipe([(a-11, b+12), (a+11-6*open_lid, b+12+12*open_lid)], 3, GOLD)
    grip(p)


def draw(dst, scene, d, n, home):
    h = min(scene.current_height(), dst.get_width()*.19, dst.get_height()*.34)
    scale = h / scene.current_height()
    side, t = scene.facing, scene.anim
    line, pause, reply = (beat(d, i) for i in (1, 2, 3))
    active = d.index in (1, 2, 3, 4)
    reveal = ease(line, 0, .08)*(1-ease(beat(d, 4)))
    p = Prop(dst, scene.x, scene.y, side, h)
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {131: "detective", 132: "robe", 133: "tie", 134: "artist", 135: "sax",
                  136: "space", 137: "space", 138: "cloak", 139: "doctor", 140: "santa"}[n]
    step = sin(t*14) if d.index in (0, 6) else 0
    x, y = scene.x, scene.y
    angle = scene.spin
    if n == 135:
        angle = 8*sin(t*6)*(1-pause) - side*18*sin(pi*reply)
    elif n == 136:
        float_up = ease(line, .04, .9)*(1-ease(reply, .65, 1))
        dx, dy = (56+16*sin(t*2))*float_up, (22+4*cos(t*2))*float_up
        x, y = p.point(dx, dy)
        angle = 360*side*ease(reply, .1, .79)
        if float_up:
            p.pipe([(0, 2), (dx*.3, 11+sin(4*t)), (dx*.6, 7), (dx, dy+11)], 2, LIGHT)
    elif n == 138:
        dodge = ease(reply, 0, .12)*reveal
        x, y = p.point(-18*dodge, 10*sin(pi*dodge))
        angle = 18*side*dodge
    elif n == 139:
        angle = -side*(54+4*sin(t*4))*reveal*(1-ease(pause))
    elif n == 131:
        angle = -side*10*sin(pi*line)
    hit = draw_actor(dst, scene, x, y, facing=side, scale=scale, angle=angle, outfit=outfit,
                     stride=step, support="floor", nod=sin(t*3), startled=n == 138 and bool(reply))
    if active and reveal > .05:
        count = d.settings["clones"]
        if n == 131:
            detective(p, line, reply, t)
        elif n == 132:
            judge(p, line, pause, reply, t)
        elif n == 133:
            ticket(p, scene, scale, count, line, pause, reply, t)
        elif n == 134:
            paint(p, t, .64*line+.36*reply)
        elif n == 135:
            music(p, reply, t)
        elif n == 137:
            alien(p, reply, t)
        elif n == 138:
            vampire(p, reply, t)
        elif n == 139:
            memory(p, reply, t)
        elif n == 140:
            santa(p, scene, scale, count, reply, t)
    return hit.centerx, min(hit.top, round(scene.y-h*1.54))
