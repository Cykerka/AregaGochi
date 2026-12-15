"""Physical comedy for the original catalogue. Distances are in actor heights."""
from math import cos, pi, sin
import pygame
from aregagochi.ui.actor import draw_actor, INK, LIGHT, GOLD, RED, MINT, SHADE

AIR = (22, 23, 28)


def ease(t, start=0., end=1.):
    u = max(0., min(1., (t-start)/(end-start)))
    return u*u*(3-2*u)


def beat(d, index):
    if d.index != index:
        return float(d.index > index)
    return min(1., d.elapsed / d.beats[index][1])


def canopy(dst, x, y, size, umbrella, flip, side):
    """Five stitched gores with a shared rim, pivoting about the ferrule."""
    k = max(1, round(size/65))
    r = (.64 if umbrella else .82)*size
    cx = x + (.19*side*size if umbrella else 0)
    cy = y - (1.46 if umbrella else 1.65)*size
    depth = (.31 if umbrella else .39)*size*(1-1.65*flip)
    rim = [(round(cx+r*(i/2.5-1)), round(cy+depth)) for i in range(6)]
    if umbrella:
        grip = (round(x+side*.24*size), round(y-size*.36))
        pygame.draw.line(dst, INK, (cx, cy-.05*size), grip, k*3)
        pygame.draw.line(dst, GOLD, (cx, cy-.05*size), grip, k)
        pygame.draw.circle(dst, INK, grip, k*3)
        pygame.draw.circle(dst, "#ffd197", grip, k*2)
    else:
        for i, point in enumerate(rim):
            harness = (x+(-1 if i<3 else 1)*size*.31, y-.38*size)
            pygame.draw.line(dst, INK, point, harness, k+2)
            pygame.draw.line(dst, LIGHT, point, harness, k)
    colors = ("#006c82", MINT, "#28adbc", MINT, "#006c82") if umbrella else (RED, LIGHT, "#ff7146", LIGHT, RED)
    for i, color in enumerate(colors):
        a, b = rim[i:i+2]
        pts = [(cx,cy), (cx+(a[0]-cx)*.69,cy+depth*.16), a,
               ((a[0]+b[0])/2,a[1]-.12*depth), b, (cx+(b[0]-cx)*.69,cy+depth*.16)]
        pygame.draw.polygon(dst, color, pts)
        pygame.draw.lines(dst, INK, True, pts, k)
    pygame.draw.circle(dst, INK, (cx,cy), 2*k)
    pygame.draw.circle(dst, GOLD, (cx,cy), k)



def burst(dst, x, y, h, t):
    if 0 < t < 1:
        for i in range(10):
            a = pi*(i+.5)/10
            r = h*(.24+.55*t)
            pos = (x+r*cos(a), y-r*sin(a)*(1-t))
            pygame.draw.circle(dst, LIGHT if i%2 else GOLD, pos, max(1,round(h*.06*(1-t))))


def draw_air(dst, scene, d, n, home):
    side = scene.facing
    h = min(scene.current_height(), dst.get_height()*.37, dst.get_width()*.29)
    enter, line, pause, reply = [beat(d, i) for i in range(4)]
    floor = scene.y
    leaving = d.beats[d.index][0] == "exit"
    x = scene.x if leaving else home
    y = floor
    angle = 0.
    face = None
    top = floor
    outfit = {22:"tie", 23:"helmet", 28:"space"}[n]
    if d.settings["costume"] != "auto":
        outfit = d.settings["costume"]
    if n in (22, 23):
        # Drift, sudden loss of lift, and a rebound. The chute folds sideways.
        glide = enter+line
        drop = ease(pause, .05, .78)
        y -= (floor+h)*(1-ease(enter)) + h*(.35-.21*line)*(1-drop)
        y -= h*.11*sin(pi*ease(pause,.78,1))
        swing = sin(glide*2*pi)*(1-drop)
        x += side*h*.23*swing
        angle = -side*12*swing
        flip = ease(line,.63,.72) if n==22 else 0
        fold = ease(pause,.27,1)
        if fold < 1:
            canopy(dst,x+side*h*.57*fold,y-h*1.18*fold,h*(1-fold),
                         n==22,flip,side)
        top = floor-2.1*h if not pause else floor-1.15*h
        if flip > 0 or pause > 0:
            face = "surprised" if reply < .16 else "rage" if n==22 else None
        burst(dst,x,floor,h,ease(pause,.75,1))
        if n==23:
            # Dispatch sent a second jumper. His landing strip is our helmet.
            fall = ease(reply,.04,.47)
            mini_y = -h*.12+(floor-h*.96)*fall - h*.09*sin(pi*ease(reply,.47,.59))
            mini_x = x+side*(1-ease(fall,.59,1))*min(dst.get_width()*.41, h*2.6)
            if reply > 0:
                shrink = ease(reply,.31,.42)
                if shrink < 1:
                    canopy(dst,mini_x,mini_y-.48*h*shrink,h*.32*(1-shrink),False,0,side)
                draw_actor(dst,scene,mini_x,mini_y,scale=.32*h/scene.current_height(),
                           facing=-side,clone=True,outfit="glasses",nod=sin(scene.anim*4))
                top = floor-h*1.52
                if fall == 1:
                    face = "blink" if reply < .55 else "rage"
                    angle = 6*side*sin(pi*ease(reply,.47,.64))
    else:
        # A fiery entry, then the package itself arrives a beat late.
        t = ease(enter,0,.83)
        x += side*h*1.32*(1-t)
        y -= (floor+h)*(1-t) + h*.22*sin(pi*ease(enter,.83,1))
        angle = -side*340*(1-t)
        for i in range(14):
            r = round(h*(.29-.018*i)*(1-ease(enter,.78,.96)))
            if r:
                pos = (x+side*i*h*.059,y-h*(.5+i*.14))
                pygame.draw.circle(dst, (RED,"#ff763a",GOLD)[i%3],pos,r)
        burst(dst,x,floor,h,ease(enter,.8,1))
        fall = ease(pause,0,.82)
        bounce = ease(reply,0,.23)
        rock_x = home+side*h*.62*bounce
        rock_y = -h*.15 + (floor-h*1.04)*fall + h*(1.05*bounce-.48*sin(pi*bounce))
        if pause:
            remaining = 1-ease(beat(d, len(d.beats)-1),0,.45)
            for color, radius in ((INK,.15),("#b36d59",.13),("#edac70",.095)):
                pygame.draw.circle(dst,color,(rock_x,rock_y),round(h*radius*remaining))
            for dx,dy in ((-.06,.05),(.03,-.04),(.07,.06)):
                pygame.draw.circle(dst,"#874956",(rock_x+dx*h,rock_y+dy*h),round(h*.031*remaining))
            if fall == 1:
                face = "blink" if reply < .1 else "rage"
                angle = side*15*sin(pi*ease(reply,0,.18))
            top = floor-1.4*h
    hit = draw_actor(dst,scene,x,y,scale=h/scene.current_height(),outfit=outfit,
                     facing=-side if leaving else side,angle=angle+scene.spin,
                     stride=sin(scene.anim*16) if leaving else 0,
                     nod=sin(scene.anim*2.6),expression=face)
    return hit.centerx, round(min(top, hit.top, y-h*1.14))
