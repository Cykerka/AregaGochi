"""The farewell, daily rituals and boot greeting, 160–180.

Work in actor coordinates (52 units high). The desk, bed and other supports
stay at the entrance point while the actor can leave it and still be grabbed.
"""
from math import cos, pi, sin, tau

from aregagochi.ui.acrobats import pulse
from aregagochi.ui.actor import GOLD, INK, LIGHT, MINT, OCHRE, RED, SHADE, SKIN, draw_actor
from aregagochi.ui.props import Prop, box, glint, grip, lettering
from aregagochi.ui.stunts import beat, burst, ease

BLUE = "#557bc2"
PINK = "#f28395"
COSTUMES = {
    161: "night", 162: "night", 163: "robe", 165: "chef", 166: "tie",
    169: "tie", 170: "robe", 171: "night", 172: "night", 173: "night",
    174: "detective", 175: "night", 176: "beach", 177: "tie", 178: "glasses",
    179: "tux",
}


class Stage(Prop):
    def __init__(self, dst, scene, director, number):
        h = min(scene.current_height(), dst.get_width()*.20, dst.get_height()*.33)
        super().__init__(dst, scene.x, scene.y, scene.facing, h)
        self.scene = scene
        self.scale = h / scene.current_height()
        self.t = scene.anim
        self.period = director.period
        self.clones = director.settings["clones"]
        self.outfit = director.settings["costume"]
        if self.outfit == "auto":
            self.outfit = COSTUMES.get(number, director.costume)
        self.reset = 1 - ease(beat(director, 4))

    def actor(self, x=0, y=0, *, tilt=0, stride=0, turn=False, **pose):
        return draw_actor(self.dst, self.scene, *self.point(x, y),
                          facing=-self.side if turn else self.side, outfit=self.outfit,
                          scale=self.scale, support="floor", stride=stride,
                          angle=self.scene.spin+self.side*tilt, **pose)

    def hand(self, x, y, start=(13, 17)):
        self.pipe([start, (x, y)], 4, SHADE)
        self.disc(x, y, 4, INK)
        self.disc(x, y, 3, SKIN)


def farewell(p, a, b, c):
    # The loose end of the scarf is caught in the luggage.
    pull = ease(a, .2, 1)*(1-ease(b))
    x = -27*pull + 11*pulse(c, 0, .21)
    hit = p.actor(x, 7*sin(pi*b), turn=not b, tilt=9*pull-12*sin(pi*b),
                  stride=sin(18*p.t)*pull, startled=.3 < b and c < .22)
    p.pipe([(42, 14), (42, 22), (54, 22), (54, 14)], 2, GOLD)
    box(p, 30, 0, 36, 16, OCHRE)
    for u in (36, 56):
        box(p, u, 0, 4, 16, GOLD)
    p.pipe([(x-10, 23), (x+10, 24), (21, 9+12*pull), (46, 17)], 5, RED)
    if c:
        p.hand(20 + 4*sin(25*c), 33)
    return hit


def dawn(p, a, b, c):
    # Sunrise in a window. The blind goes straight back down.
    box(p, 29, 4, 61, 57, OCHRE)
    box(p, 33, 7, 53, 50, BLUE if a < .46 else "#ffbc81")
    sun = 19 + 25*ease(a, .1, .92)
    p.disc(60, sun, 12, LIGHT)
    p.disc(60, sun, 10, GOLD)
    p.panel([(33, 8), (33, 23), (47, 16), (67, 28), (85, 14), (85, 8)], MINT)
    p.pipe([(59, 8), (59, 58)], 2, OCHRE)
    drop = ease(b, .32, .97)
    for j in range(9):
        box(p, 32, 55-j*5.5*drop, 55, 5, SHADE)
    y = 34-22*drop
    p.pipe([(31, 57), (23, y)], 1, LIGHT)
    hit = p.actor(tilt=-7*drop, squash=.23*drop*p.reset, expression="sleep" if c else None)
    p.hand(23, y)
    return hit


def alarm(p, a, b, c):
    damp = 1-ease(b, .17, .59)
    x, y = 44 + 3*sin(46*a)*damp, 19 + 8*abs(sin(a*25))*damp
    for sign in (-1, 1):
        p.pipe([(x+sign*9, y-11), (x+sign*13, y-18)], 3, SHADE)
        p.disc(x+sign*13, y+13, 7, INK)
        p.disc(x+sign*13, y+13, 5, RED)
    p.disc(x, y, 17, INK)
    p.disc(x, y, 15, LIGHT)
    u = tau*(.25-2*a-.082*ease(b))
    p.pipe([(x-6, y+4), (x, y), (x+11*cos(u), y+11*sin(u))], 2, SHADE)
    box(p, x-5, y+15, 10, 3+4*damp, GOLD)
    hit = p.actor(tilt=-10*pulse(b, 0, .7), expression="rage" if damp else "blink")
    reach = ease(a, .61, 1)*(1-ease(c, .06, .23))
    p.hand(13+31*reach, 17+(22+8*damp)*reach)
    if c:
        rise = 10*ease(c, 0, .22)
        box(p, 64, 15+rise, 31, 17, MINT)
        lettering(p, "+5", 79, 24+rise, 20, 10)
    return hit


def coffee(p, a, b, c):
    sip = pulse(a, .28, .77) + pulse(c, .05, .38)
    jolt = pulse(a, .76, .95) + pulse(c, .37, .61)
    x, y = 29-15*sip, 11+11*sip+14*jolt
    hit = p.actor(y=14*jolt, expression="blink" if sip > .6 else None, startled=jolt > .2)
    p.pipe([(x-8, y+2), (x-15, y+3), (x-15, y+10), (x-8, y+11)], 2, MINT)
    box(p, x-9, y, 19, 14, MINT)
    box(p, x-8, y+11, 17, 3, OCHRE)
    p.hand(x-12, y+5, start=(12, 17+14*jolt))
    for j in range(2):
        u = (p.t*.78 + j*.5) % 1
        p.pipe([(x+2, y+16+10*u), (x+5, y+19+10*u), (x+2, y+22+10*u)], .8, LIGHT)
    box(p, 50, 8, 42, 22, SHADE)
    box(p, 91, 14, 5, 10, LIGHT)
    for i in range(int(a > .65)+int(c > .29)):
        box(p, 54+18*i, 12, 15, 14, MINT)
    if c > .29:
        glint(p, 98, 36, 8+sin(8*p.t), GOLD)
    return hit


def exercise(p, a, b, c):
    lift = sin(3*pi*a)**2
    drop = ease(b, .1, .76)
    hit = p.actor(squash=.16*(1-lift)*(1-drop), expression="rage" if lift > .65 else None,
                  startled=.6 < b and c < .15)
    for sign in (-1, 1):
        x, y = sign*(29 + 8*drop), 17 + 30*lift - 9*drop
        p.hand(x, y, (sign*12, 16))
        p.pipe([(x-8, y), (x+8, y)], 2, LIGHT)
        for u in (x-9, x+6):
            box(p, u, y-7, 4, 14, RED)
        burst(p.dst, *p.point(x, 0), 18*p.unit, ease(c, 0, .17))
    return hit


def breakfast(p, a, b, c):
    # Slide back and forth. The sausage finally balances across the bread.
    bias = cos(9*a+9*b+11*c)*(1-ease(c, .1, .65))
    y = 14+4*sin(pi*b)
    hit = p.actor(tilt=8*bias, expression="chew" if c > .6 else None)
    p.pipe([(14, y), (80, y)], 3, LIGHT)
    for i in (0, 12):
        box(p, 29, y+2+i, 34, 6, OCHRE)
        box(p, 32, y+3+i, 28, 4, GOLD)
    x = 46+19*bias
    p.pipe([(x-29, y+10), (x+29, y+10)], 6, RED)
    for u in range(-24, 29, 8):
        p.disc(x+u, y+10, 1.2, PINK)
    p.hand(17, y)
    return hit


def briefcase(p, a, b, c):
    run = ease(a, .27, 1)
    chase = ease(b+c, .2, 1.35) * (1-ease(c, .61, 1))
    x = 35 + 64*run
    y = 3 + 10*run + 3*abs(sin(21*a))
    for s in (-1, 1):
        foot = x+s*(8+6*sin(21*a))
        p.pipe([(x+s*7, y), (foot, 3), (foot+6, 3)], 3, SHADE)
    p.pipe([(x-6,y+17), (x-6,y+26), (x+6,y+26), (x+6,y+17)], 2, OCHRE)
    box(p, x-21, y, 42, 20, OCHRE)
    box(p, x-21, y+9, 42, 10, "#da8456")
    box(p, x-4, y+6, 8, 7, GOLD)
    hit = p.actor(x=58*chase, tilt=-12*chase, stride=sin(p.t*19) if chase else 0,
                  turn=c>.61, startled=.26 < a and c < .3)
    if b and c < .61:
        p.hand(18+58*chase, 19, (10+58*chase, 16))
    return hit


def bento(p, a, b, c):
    lid = ease(a, .06, .49)
    box(p, 30, 2, 59, 23, RED)
    for i, color in enumerate((LIGHT, MINT, GOLD)):
        box(p, 33+i*18, 6, 16, 16, color)
    box(p, 29, 5+20*lid, 61, 21-16*lid, PINK)
    lift = ease(a, .57, .98)
    eat = ease(b)
    x, y = 41-30*eat, 15+28*lift-15*eat
    if eat < .94:
        p.disc(x, y, 6, LIGHT)
        p.disc(x, y, 3, RED)
    hit = p.actor(expression="chew" if c else None, nod=1.5*sin(25*c))
    if lift and c < .18:
        for dx in (-4, 4):
            p.pipe([(12, 15), (x+dx, y)], 1.5, OCHRE)
        grip(p)
    return hit


def nap(p, a, b, c):
    # The canvas and its passenger swing together between two posts.
    for x in (29, 132):
        p.pipe([(x, 0), (x, 42)], 4, OCHRE)
        p.disc(x, 43, 4, GOLD)
    lie = ease(a, .24, .84)*p.reset
    x = 80 + 12*sin(11*c)*lie
    y = 19 - 8*lie + 3*cos(22*c)*lie
    p.panel([(29, 41), (x-20, y+2), (x+20, y+2), (132, 41),
             (x+22, y-3), (x, y-6), (x-22, y-3)], MINT)
    hit = p.actor(x*lie, y*lie+32*sin(pi*lie), tilt=86*lie, expression="sleep" if lie>.93 else None)
    snores(p, x+23, 46, lie)
    return hit


def snores(p, x, y, amount):
    if amount > .88:
        for i in (0, .5):
            q = (.46*p.t+i)%1
            lettering(p, "Z", x+14*q, y+20*q, 5+4*q, 6+5*q, LIGHT)


def closed(p, a, b, c):
    box(p, 27, 0, 47, 10, OCHRE)
    box(p, 28, 10, 45, 3, LIGHT)
    press = pulse(b, 0, .93)
    y = 29-16*press
    p.pipe([(40, y), (40, y+15)], 5, SHADE)
    p.disc(40, y+14, 6, RED)
    box(p, 30, y, 20, 4, SHADE)
    hit = p.actor(tilt=-12*press, turn=c>.5)
    if c < .48:
        p.hand(40, y+9)
    if b > .47:
        box(p, 34, 12, 12, 2, RED)
    rotation = abs(cos(pi*ease(b)))
    box(p, 100, 1, 4, 28, OCHRE)
    box(p, 102-25*rotation, 22, 50*rotation, 22, LIGHT)
    if rotation > .1:
        lettering(p, "ЗАКРЫТО" if b > .5 else "ОТКРЫТО", 102, 33, 44*rotation, 8, RED if b > .5 else INK)
    return hit


def recliner(p, a, b, c):
    sit = ease(a, .19, .63)*p.reset
    leg = ease(b)*p.reset
    p.pipe([(63, 5), (63, 16)], 6, SHADE)
    box(p, 45, 1, 35, 6, OCHRE)
    box(p, 37, 14, 54, 9, RED)
    p.pipe([(41, 21), (35-12*leg, 57)], 9, RED)
    p.pipe([(88, 17), (90+28*leg, 8+12*leg)], 5, OCHRE)
    box(p, 82+25*leg, 9+12*leg, 16, 6, RED)
    hit = p.actor(65*sit, 23*sit+18*sin(pi*sit), tilt=34*leg, squash=.2*sit)
    if leg:
        box(p, 72, 34, 18, 7, SHADE)
        p.disc(86, 38, 1.5, RED)
        glint(p, 93, 39, 6*pulse(c, .2, .33), GOLD)
    return hit


def pillow(p, a, b, c):
    # He negotiates with a pillow, launches it, then falls asleep on it.
    toss = ease(a, .37, .9)
    lie = ease(b)*p.reset
    x, y = 31+59*toss, 17-9*toss + 39*sin(pi*toss)
    box(p, 24, 1, 93, 6, BLUE)
    p.panel([(x-18,y+8), (x-16,y), (x-19,y-6), (x+17,y-6),
             (x+15,y+2), (x+19,y+9), (x,y+6)], LIGHT)
    hit = p.actor(67*lie, 10*lie+24*sin(pi*lie), tilt=-90*lie, expression="sleep" if lie>.8 else None)
    if lie:
        # Blanket rises on every breath without changing the grab silhouette.
        blanket = 47*lie
        box(p, 25, 8, blanket, 19+2*sin(c*16), BLUE)
        for i in range(3):
            glint(p, 32+15*i*lie, 18, 4*lie, LIGHT)
    snores(p, 103, 42, lie)
    return hit


def moonlight(p, a, b, c):
    creep = ease(a, .12, .92)*(1-ease(c, .62, .95))
    peek = ease(b)*(1-ease(c, .61, .94))
    x = 53*creep
    y = 35+14*sin(pi*a)
    p.disc(106, y, 16, GOLD)
    p.disc(112, y+6, 14, SHADE)
    for i in range(4):
        glint(p, 84+i*14, 17+i%2*36, 2+sin(p.t*4+i), LIGHT)
    hit = p.actor(x, 0, tilt=-14*peek, stride=.7*sin(22*creep), squash=.09*creep,
                  turn=c>.62, nod=1.5*peek)
    box(p, x+15, 13, 17, 4, GOLD)
    box(p, x+20, 17, 7, 14, LIGHT)
    p.panel([(x+20,31), (x+23+2*sin(p.t*9),39), (x+27,31)], GOLD)
    p.hand(x+16, 15, (x+10, 14))
    return hit


def headcount(p, a, b, c):
    # The sleepers jump the fence in sequence, then reverse the count.
    box(p, 32, 7, 30, 5, OCHRE)
    for x in range(35, 62, 10):
        p.panel([(x,0), (x,17), (x+3,21), (x+6,17), (x+6,0)], LIGHT)
    count = min(3, p.clones)
    for i in range(max(1, count)):
        u = ease(a, .24*i, .48+.24*i)
        if not u:
            continue
        x = 18 + (55+(max(1,count)-i-1)*30)*u
        y = 39*sin(pi*u)
        if count:
            draw_actor(p.dst, p.scene, *p.point(x,y), outfit="night", support="floor",
                       scale=.54*p.scale, clone=True, facing=p.side if b < .4 else -p.side,
                       angle=14*p.side*sin(tau*u), nod=sin(3*p.t+i))
        else:
            # Solo rehearsal still gets a woolly critic, never a forbidden clone.
            for offset in (-8, 6):
                p.pipe([(x+offset, y+2), (x+offset, y+12)], 2, SHADE)
            for j in range(7):
                p.disc(x+8*cos(j), y+16+5*sin(j), 7, LIGHT)
            p.disc(x-11, y+18, 7, INK)
            p.disc(x-13, y+20, 2, LIGHT)
        vote = ease(c, i*.13, .25+i*.13)
        if vote:
            p.pipe([(x+5, 9), (x+10, 38*vote+9)], 2, OCHRE)
            box(p, x-1, 36*vote+6, 22, 15, GOLD)
            lettering(p, "1", x+10, 36*vote+13, 6, 9)
    return p.actor(tilt=6*sin(3*tau*a), expression="surprised" if c > .24 else None)


def night_watch(p, a, b, c):
    angle = .16 + .27*sin(10*a+2*b)
    x, y = 102, 16+95*angle
    p.panel([(28, 16), (x, max(0,y-15)), (x, y+15)], "#fddf97")
    p.pipe([(12,17), (26,17)], 6, SHADE)
    box(p, 24, 11, 7, 13, GOLD)
    hit = p.actor(nod=2*sin(10*a), tilt=4*sin(10*a))
    grip(p)
    if b > .3:
        for i in (0, 10):
            p.disc(78+i, 24, 4, LIGHT)
            p.disc(77+i, 24, 2, INK)
        ticket = ease(c, .05, .42)
        if ticket:
            u = 30 + 51*ticket
            v = 3 + 29*sin(pi*ticket)
            box(p, u-11, v, 22, 27, LIGHT)
            for k in range(3):
                p.pipe([(u-7,v+23-k*4), (u+6,v+23-k*4)], 1, SHADE)
            p.disc(u+3, v+7, 4, RED)
    return hit


def nightmare(p, a, b, c):
    lie = ease(a, .04, .3)*(1-ease(b, .24, .83))
    jump = pulse(b, .3, .99)
    hit = p.actor(18*lie, 27*jump, tilt=-82*lie, expression="sleep" if lie>.9 else None,
                  startled=b>.35 and c<.43)
    progress = min(99, int(ease(a, .22, .92)*100))
    if a>.18 and c < .81:
        p.disc(39, 35, 3, LIGHT)
        p.disc(46, 40, 4, LIGHT)
        box(p, 51, 31, 78, 33, BLUE)
        lettering(p, str(progress)+"%", 90, 54, 23, 10, LIGHT)
        box(p, 58, 36, 64, 8, INK)
        box(p, 59, 37, .62*progress, 6, MINT if progress < 99 else RED)
        for i in range(7):
            u = p.t*6+i*.65
            p.disc(116+6*cos(u), 54+6*sin(u), 1+i*.12, LIGHT)
    return hit


def weekend(p, a, b, c):
    spread = ease(a, .16, .49)
    sit = ease(a, .54, .99)*p.reset
    # Parasol opens above the empty end so there is room for the straw hat.
    p.pipe([(116, 0), (116, 67)], 3, OCHRE)
    for i in range(4):
        x = 116+(i-2)*18*spread
        p.panel([(116, 67), (x, 49), (x+18*spread, 49)], RED if i%2 else LIGHT)
    p.disc(116, 68, 3, GOLD)
    for start, end in ((38,95), (95,38)):
        p.pipe([(start, 1), (end, 17)], 3, OCHRE)
    p.pipe([(24, 47), (45, 18), (96, 18)], 5, MINT)
    escape = ease(c, .1, .65)
    if escape < 1:
        x = 65*sit+63*escape
        p.pipe([(x-16, 2), (x+16, 2)], 2.8*(1-escape), INK)
    hit = p.actor(63*sit, 20*sit+15*sin(pi*sit), tilt=36*sit, squash=.18*sit)
    if sit > .95:
        box(p, 79, 19, 13, 13, GOLD)
        p.pipe([(87, 25), (87, 36), (83, 40)], 1, RED)
    return hit


def monday(p, a, b, c):
    # A tear-off calendar lands flat just as the actor steps onto the page.
    fall = ease(a, .41, .78)
    x, y = 56, 34*(1-fall**2) + 8*pulse(a, .78, .92)
    box(p, x-24, y, 48, 34, LIGHT)
    box(p, x-24, y+25, 48, 10, RED)
    for k in (-13, 13):
        p.pipe([(x+k, y+31), (x+k,y+38)], 3, SHADE)
    lettering(p, "ПН", x, y+13, 23, 14, RED)
    page = ease(b)
    if page:
        box(p, 33+50*page, 1, 45, 5, LIGHT)
    step = ease(a, .8, 1) + 2*page
    recover = 1-ease(c, .32, .86)
    return p.actor(34*step*recover, 38*page*(1-page), tilt=-91*page*recover,
                   stride=sin(10*step*recover), startled=page>.28 and c<.56)


def friday(p, a, b, c):
    dance = ease(b)*p.reset
    h = abs(sin(8*pi*c))*dance
    hit = p.actor(7*sin(4*pi*c)*dance, 11*h, tilt=15*sin(8*pi*c)*dance,
                  stride=sin(8*pi*c)*dance)
    box(p, 48, 1, 21, 25, MINT)
    box(p, 53, 26, 11, 14, MINT)
    box(p, 49, 9, 19, 13, GOLD)
    lettering(p, "ЛИМОН", 58, 15, 15, 5)
    cap = ease(b + 4*c, .03, 1.86)
    box(p, 52+68*cap, 39+32*sin(pi*cap)-38*cap, 13, 6, OCHRE)
    for i in range(13):
        v = ease(b+4*c, .08*i, 1.73+.18*i)
        if 0 < v < 1:
            x = 58+v*(i-4)*10
            y = 39*(1-v)+(38+i%5*3)*sin(pi*v)
            box(p, x, y, 3, 4, (PINK, GOLD, BLUE, MINT)[i%4])
    return hit


def birthday(p, a, b, c):
    breathe = pulse(a, .56, .99)
    blow = pulse(b, 0, 1)
    hit = p.actor(tilt=11*breathe-15*blow, squash=-.06*breathe,
                  expression="chew" if blow else "surprised" if c > .58 else None)
    box(p, 29, 0, 68, 5, SHADE)
    for i in range(2):
        x, y = 34+8*i, 5+14*i
        box(p, x, y, 58-16*i, 14, PINK)
        box(p, x, y+9, 58-16*i, 5, LIGHT)
        for j in range(5-i):
            p.disc(x+5+j*11, y+9, 3, LIGHT)
    for i in range(3):
        x = 48+15*i
        box(p, x-2, 33, 4, 11, BLUE)
        if b < .24+i*.21 or i == 2 and c > .58:
            p.panel([(x-3,44), (x+2*sin(p.t*8+i),54), (x+3,44)], GOLD)
        elif c < .35:
            p.pipe([(x,45), (x+7,51), (x+5,57)], 1, LIGHT)
    if blow:
        for y in (29,33):
            p.pipe([(13, y), (17+44*blow, y+7)], 1, LIGHT)
    return hit


def greeting(p, a, b, c):
    # Use the director's active time period, including rehearsal clock overrides.
    night = p.period in (0, 1, 5)
    box(p, 79, 2, 48, 48, BLUE if night else MINT)
    p.panel([(72, 49), (103, 68), (135, 49)], RED)
    box(p, 87, 2, 18, 33, OCHRE)
    p.disc(100, 16, 2, GOLD)
    box(p, 109, 21, 14, 14, GOLD if night else LIGHT)
    p.pipe([(116, 21), (116, 35)], 1, SHADE)
    p.pipe([(109, 28), (123, 28)], 1, SHADE)
    if night:
        glint(p, 66, 58, 5+sin(p.t*3), LIGHT)
    else:
        p.disc(64, 56, 8, GOLD)
    hit = p.actor(nod=sin(5*a), tilt=-13*pulse(c, .17, .54))
    release = ease(c, .03, .47)
    x = 20+26*release
    y = 18+8*sin(pi*a)+19*sin(pi*release)-14*release
    if release < .18:
        p.hand(x-3, y)
    p.pipe([(x, y), (x+20, y), (x+20, y-4)], 3, GOLD)
    p.disc(x, y, 7, INK)
    p.disc(x, y, 6, GOLD)
    p.disc(x, y, 3, INK)
    glint(p, x+4, y+4, 6*pulse(a, .15, .51), LIGHT)
    lift = ease(b)*(1-ease(c, .48, .75))
    p.panel([(31, 1+20*lift), (74, 1), (84, 8), (41, 8+20*lift)], RED)
    p.pipe([(39, 5+20*lift), (76, 5)], 1, GOLD)
    return hit


ACTS = (farewell, dawn, alarm, coffee, exercise, breakfast, briefcase, bento, nap,
        closed, recliner, pillow, moonlight, headcount, night_watch, nightmare,
        weekend, monday, friday, birthday, greeting)


def draw(dst, scene, director, number, home):
    p = Stage(dst, scene, director, number)
    phase = director.beats[director.index][0]
    if phase in ("enter", "exit", "bow"):
        hit = p.actor(turn=phase == "exit", stride=sin(p.t*14) if phase != "bow" else 0)
    else:
        hit = ACTS[number-160](p, beat(director, 1), beat(director, 2), beat(director, 3))
    return hit.centerx, min(hit.top, p.point(0, 81)[1])
