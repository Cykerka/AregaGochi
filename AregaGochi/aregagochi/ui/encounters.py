"""Audience interaction and the little comedy club, 141–158."""
from math import cos, pi, sin, tau

from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, draw_actor
from aregagochi.ui.props import Prop, box, glint, grip, lettering
from aregagochi.ui.stunts import beat, burst, ease


def cursor_props(p, n, a, b, c, t, near):
    if n == 141:
        # A pair of opera glasses turns the watcher into the watched.
        raise_up = ease(a, .08, .64)*(1-ease(c, .12, .34))
        x, y = 33 - 27*raise_up, 19+13*raise_up
        p.pipe([(13, 17), (x, y)], 3, SHADE)
        for side in (-1, 1):
            cx = x+side*8
            for r, color in ((9, INK), (7, GOLD), (6, "#67bade")):
                p.disc(cx, y, r, color)
            p.disc(cx+2*sin(t*4), y, 3, INK)
            glint(p, cx-2, y+3, 3, LIGHT)
        grip(p)
    elif n == 142:
        height = 4+35*ease(a, .06, .66)*(1-ease(c, .51, .96))
        box(p, -20, 1, 42, height, OCHRE)
        box(p, -22, height, 46, 5, GOLD)
        if height > 19:
            lettering(p, "ПУСТО", 1, height/2, 30, 7, LIGHT)
    elif n == 143:
        p.pipe([(13, 17), (26, 49)], 2, LIGHT)
        for i in range(5):
            for j in range(3):
                box(p, 26+5*i, 35+5*j+2*sin(t*8+i), 5, 5, LIGHT if (i+j)%2 else INK)
        grip(p)
    elif n == 144:
        strength = ease(a, .25, .72)
        for i in range(3):
            glint(p, 17+i*10, 48+6*sin(7*t+i), (5+2*i)*strength, RED)
        box(p, 21, 2, 35, 24, LIGHT)
        lettering(p, "ЖАЛОБЫ", 39, 20, 29, 5)
        box(p, 24, 8, 29, 4, INK)
        if b:
            box(p, 30, 10, 16, 15-14*ease(c, .1, .4), GOLD)
    elif n == 145:
        width = 6 + 19*ease(a, .12, .62)
        y = 6+13*ease(b)+4*near+sin(3*t)
        box(p, 3-width, y, width*2, 31, LIGHT)
        p.pipe([(3, y), (3, y+30)], 1, SHADE)
        if width > 16:
            lettering(p, "ВЕСТИ", 3, y+24, width*1.6, 6, RED)
            for i in (-1, 1):
                for j in range(4):
                    p.pipe([(3+3*i, y+4*j+4), (3+(width-4)*i, y+4*j+4)], .6, SHADE)
    elif n == 146:
        p.panel([(23, 62), (40, 64), (32, 48), (42, 48), (18, 20), (25, 42), (16, 42)], GOLD)
        glint(p, 20, 21, 8*abs(sin(t*4)), LIGHT)
    elif n == 147:
        x = 25+7*sin(t*4)
        p.pipe([(13, 17), (x, 56)], 2, OCHRE)
        p.panel([(x, 55), (x+24, 54+4*sin(t*5)), (x+27, 39+4*sin(t*5)), (x, 38)], LIGHT)
        grip(p)


def microphone(p, n, c, t, finale):
    extend = ease(c, 0, .28)*(1-ease(c, .66, .88)) if n == 153 else 0
    x, y = 22+28*extend, 30+sin(5*t)
    p.pipe([(13, 17), (x, y)], 3, SHADE)
    for r, color in ((7, INK), (5, "#8c8ca8")):
        p.disc(x, y, r, color)
    p.pipe([(x-4, y), (x+4, y)], .8, LIGHT)
    grip(p)
    if n == 153:
        box(p, 58, 16, 21, 28, LIGHT)
        lettering(p, "?", 68, 30, 9, 15, RED)
        return
    if n == 149:
        # Three empty seats and their tickets, never extra draggable actors.
        for i in range(3):
            x = 52+i*23
            box(p, x-10, 0, 20, 25, RED)
            box(p, x-11, 7, 22, 5, "#ff856f")
            y = 12+12*c*abs(sin(t*4+i))
            box(p, x-7, y, 14, 9, LIGHT)
            lettering(p, str(i+1), x, y+4, 4, 5)
    else:
        box(p, 40, 2, 46, 23, SHADE)
        for i in range(9):
            height = 3+14*abs(sin(6*t+i)*cos(t+i))
            box(p, 43+4.5*i, 5, 3, height, MINT if height < 15 else GOLD)
    if finale:
        burst(p.dst, *p.point(70, 32), 47*p.unit, finale)


def candle(p, a, c, t):
    box(p, 34, 0, 39, 6, GOLD)
    height = 32 - 20*c
    box(p, 45, 5, 17, height, LIGHT)
    y = 5+height
    p.pipe([(53, y), (53, y+5)], 1, INK)
    if c < .58:
        p.panel([(45, y+9), (55+4*sin(t*7), y+26), (62, y+9), (54, y+3)], GOLD)
        p.disc(53, y+10, 4, RED)
    else:
        for i in range(5):
            f = (c-.58)*2+i*.04
            p.disc(53+5*sin(t*5+i), y+6+35*f, 3*(1-f), "#c6cfdd")


def bouquet(p, a, c, t):
    for i in range(5):
        x = 38+10*(i-2)+3*sin(t*3)
        y = 33+12*(1-abs(i-2)*.5)+8*c
        p.pipe([(13, 17), (x, y)], 1, MINT)
        r = ease(a, .07*i, .23+.07*i)*4
        if r:
            for j in range(5):
                angle = j*tau/5+t*.55
                p.disc(x+r*cos(angle), y+r*sin(angle), r, RED if i%2 else "#fc91be")
            p.disc(x, y, r*.75, GOLD)
    p.panel([(12, 14), (19, 27), (35, 19)], LIGHT)
    grip(p)


def receipt(p, a, c, t):
    length = 40*ease(a, .04, .83)
    box(p, 29, 44-length, 28, length+1, LIGHT)
    for i in range(int(length/5)):
        p.pipe([(33, 41-i*5), (51-i%3*3, 41-i*5)], 1, SHADE)
    p.pipe([(13, 17), (29, 43)], 2, OCHRE)
    box(p, 26, 43, 34, 7, GOLD)
    if c:
        x = 56+47*ease(c, 0, .67)
        box(p, 54, 3, x-53, 10, LIGHT)
        p.disc(x, 8, 6, INK)
        p.disc(x, 8, 4, LIGHT)
        glint(p, x, 8, 3, RED)
    grip(p)


def announce(p, a, c, t):
    y = 17+12*ease(a, .15, .57)
    p.pipe([(13, 17), (24, y)], 3, RED)
    p.panel([(21, y-4), (46, y-15), (46, y+15), (21, y+4)], LIGHT)
    box(p, 45, y-15, 5, 30, RED)
    for i in range(3):
        x = 55+i*9
        r = 5+i*4+3*sin(t*7-i)
        p.pipe([(x, y-r), (x+5, y), (x, y+r)], 2, GOLD)
    grip(p)


def secret(p, a, c, t):
    box(p, 25, 0, 66, 9, OCHRE)
    rise = ease(c, .08, .44)
    box(p, 44, 4, 23, 3+20*rise, INK)
    box(p, 44+24*rise, 3, 23, 6, GOLD)
    if rise:
        box(p, 46, 7+13*rise, 19, 17, LIGHT)
        p.pipe([(50, 24+5*rise), (60, 17+5*rise)], 2, RED)
        p.pipe([(50, 17+5*rise), (60, 24+5*rise)], 2, RED)


def cards(p, a, c, t):
    turn = cos(pi*ease(a, .16, .54))
    for i in range(3):
        switch = ease(a, .55, .97)
        x = 66+(i-1)*29*cos(pi*switch)
        y = 1+i*17*sin(pi*switch)+18*sin(pi*c)
        width = 22*abs(turn)+1
        box(p, x-width/2, y, width, 33, LIGHT if turn > 0 else RED)
        if width > 12:
            if turn > 0:
                lettering(p, ("7", "А", "3")[i], x, y+17, 10, 15, RED)
            else:
                glint(p, x, y+17, 9, GOLD)


def lecture(p, a, c, t):
    x = 39+36*ease(c, .1, .74)
    box(p, x, 11, 46, 41, SHADE)
    box(p, x+20, 0, 6, 11, OCHRE)
    for i in range(4):
        box(p, x+4+10*i, 14, 7, 4+(7*i)*ease(a, .05, .7), MINT if i < 3 else RED)
    p.pipe([(13, 17), (x+37, 18+22*ease(a, .04, .72))], 1, GOLD)
    grip(p)


def trophy(p, a, c, t):
    fall = ease(c, .17, .52)
    x = 30+34*fall
    y = 10+24*ease(a, .2, .66)-33*fall+7*sin(pi*ease(c, .52, .68))
    for i in (-1, 1):
        p.pipe([(x+i*10, y+21), (x+i*17, y+21), (x+i*13, y+13), (x+i*6, y+12)], 2, GOLD)
    box(p, x-9, y, 18, 6, OCHRE)
    box(p, x-3, y+6, 6, 7, GOLD)
    p.panel([(x-12, y+25), (x+12, y+25), (x+7, y+11), (x-7, y+11)], GOLD)
    glint(p, x+7, y+23, 6+2*sin(t*5), LIGHT)
    if not fall:
        p.pipe([(13, 17), (x-8, y+3)], 3, SHADE)
        grip(p)
    burst(p.dst, *p.point(x, 4), 39*p.unit, ease(c, .52, .73))


PROPS = {150: candle, 151: bouquet, 152: receipt, 154: announce, 155: secret,
         156: cards, 157: lecture, 158: trophy}


def draw(dst, scene, d, n, home):
    w, h = dst.get_size()
    size = min(scene.current_height(), w*.19, h*.34)
    a, b, c = (beat(d, i) for i in (1, 2, 3))
    t = scene.anim
    side = scene.facing
    phase, duration = d.beats[d.index]
    active = phase in ("line", "pause")
    near = 0
    if n <= 147 and active and d.settings["cursor"] and scene.bubble.pointer:
        mx, my = scene.bubble.pointer
        if mx >= 0:
            near = ease(1-abs(mx-scene.x)/size)*ease(1-abs(my-scene.y+.5*size)/size)
    stride = sin(t*15) if phase in ("enter", "exit") else 0
    face = -side if phase == "exit" else side
    x, y, angle = scene.x, scene.y, scene.spin
    u = d.elapsed/duration
    startled = False
    if active:
        if n == 141:
            angle = side*(12*near+9*sin(pi*c))
        elif n == 142:
            x += side*size*.47*ease(b)*(1-ease(c, .12, .62))*(1-near)
        elif n in (143, 146):
            dash = ease(c, .04, .31)*(1-ease(c, .58, .89))
            if dash:
                x += side*size*1.34*dash
                face = side if c < .58 else -side
                stride = sin(t*21)
                y -= size*.06*abs(stride)
            startled = n == 146 and (near > .2 or bool(dash))
        elif n == 144:
            face = -side if b else side
        elif n == 147:
            angle = 11*sin(t*4)
        elif n in (148, 149, 153):
            angle = side*(-7*sin(pi*u) if phase == "line" else 5*sin(pi*u))
        elif n == 151:
            angle = side*9*sin(pi*c)
        elif n == 155:
            angle = -side*11*sin(pi*a)
        elif n == 158:
            startled = .4 < c < .73
            y -= size*.12*sin(pi*ease(c, .5, .68))
        x = max(size*.62, min(w-size*.62, x))
    outfit = d.settings["costume"]
    if outfit == "auto":
        outfit = {141: "detective", 145: "glasses", 148: "tie", 149: "tux", 150: "robe",
                  151: "tux", 153: "tie", 155: "detective", 156: "wizard",
                  157: "glasses", 158: "game"}.get(n, d.costume)
    hit = draw_actor(dst, scene, x, y, facing=face, scale=size/scene.current_height(),
                     angle=angle, stride=stride, support="floor", outfit=outfit,
                     nod=sin(t*3), startled=startled)
    if active:
        p = Prop(dst, x, y, side, size)
        if n <= 147:
            if n == 142:
                p.x = scene.x
            cursor_props(p, n, a, b, c, t, near)
        elif n in (148, 149, 153):
            finale = ease(u, .04, .58) if d.index == len(d.beats)-4 else 0
            microphone(p, n, c, t, finale)
        else:
            PROPS[n](p, a, c, t)
    return hit.centerx, min(hit.top, round(scene.y - size*1.44))
