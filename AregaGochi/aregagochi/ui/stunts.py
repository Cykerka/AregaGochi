"""Physical comedy for the original catalogue. Distances are in actor heights."""
from math import cos, pi, sin
import pygame
from aregagochi.ui.actor import draw_actor, INK, LIGHT, GOLD, RED, MINT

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
        if n==23 and d.settings["clones"]:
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

def draw_door(dst, scene, d, home):
    side, floor = scene.facing, scene.y
    h = min(scene.current_height(), dst.get_height()*.47, dst.get_width()*.29)
    scale = h/scene.current_height()
    line, reply = beat(d,1), beat(d,3)
    leaving = d.beats[d.index][0] == "exit"
    knock = sum(sin(pi*ease(line, t, t+.064)) for t in (.32,.41,.50))
    open_by = ease(line,.68,.94)*(1-ease(reply,.48,.54))
    shock = sin(pi*ease(reply,.50,.69))
    x = home+side*h*1.02
    y = floor+1.31*h*(1-ease(beat(d,0),0,.7))
    y += h*1.31*ease(beat(d,len(d.beats)-1),.05,.67)
    k = max(1,round(h/52))
    frame = pygame.Rect(0,0,round(.94*h),round(1.26*h))
    frame.midbottom = round(x),round(y)
    pygame.draw.rect(dst, INK, frame.inflate(k*6,k*6),border_radius=k*3)
    pygame.draw.rect(dst, "#da9152", frame, k*2)
    inside = frame.inflate(-4*k,-4*k)
    clip = dst.get_clip()
    dst.set_clip(clip.clip(inside))
    try:
        if open_by and d.settings["clones"]:
            draw_actor(dst,scene,x+side*h*.17*(1-open_by),y-k*3,scale=scale*.91,
                       facing=-side,outfit="robe",clone=True,nod=sin(scene.anim*3),
                       expression="blink" if .13<reply<.2 else "rage")
        slab = inside.copy()
        slab.width = round(inside.w*(1-.95*open_by))
        if side==1:
            slab.right = inside.right
        pygame.draw.rect(dst,"#894134",slab)
        if slab.width>k*4:
            for t in (.06,.57):
                panel = slab.inflate(-4*k,0)
                panel.height = round(.36*slab.h)
                panel.y += round(t*slab.h)
                pygame.draw.rect(dst,"#582836",panel)
                pygame.draw.rect(dst,"#bd6240",panel.inflate(-k*2,-k*2))
            knob = (slab.centerx-side*slab.w*.35,slab.centery)
            pygame.draw.circle(dst,INK,knob,k*3)
            pygame.draw.circle(dst,GOLD,knob,k*2)
            pygame.draw.circle(dst,LIGHT,knob,k)
    finally:
        dst.set_clip(clip)
    burst(dst,x-side*.46*h,y-.64*h,h,ease(reply,.51,.63))
    ax = scene.x + side*h*(.24*knock-.22*shock)
    hit = draw_actor(dst,scene,ax,floor-h*.15*shock,scale=scale,
                     outfit=d.settings["costume"] if d.settings["costume"]!="auto" else d.costume,
                     facing=-side if leaving else side,angle=scene.spin+side*(17*shock-11*knock),
                     stride=sin(scene.anim*16) if leaving or d.index==0 else 0,
                     expression="surprised" if open_by>.6 else "blink" if shock > .01 else None)
    return hit.centerx, round(floor-h*1.36)


def draw_portal(dst, scene, d, home):
    side, floor = scene.facing, scene.y
    h = min(scene.current_height(), dst.get_height()*.46, dst.get_width()*.22)
    start = round(home+side*.6*h)
    end = dst.get_width()-start
    line, pause, reply = [beat(d,i) for i in range(1,4)]
    # Freeze halfway as the two halves discover one another, then reverse at the bow.
    transfer = (.5*ease(line,.29,.64)+.5*ease(pause))*(1-ease(beat(d,len(d.beats)-2)))
    power = ease(beat(d,0),.12,.9)*(1-ease(beat(d,len(d.beats)-1),0,.51))
    leaving = d.beats[d.index][0] == "exit"
    clip = dst.get_clip()
    hits = []
    k = max(1, round(h/60))
    for i, (gate, color) in enumerate(((start,MINT),(end,GOLD))):
        sign = side if i==0 else -side
        ring = pygame.Rect(0,0,round(.29*h*power),round(1.36*h*power))
        ring.center = gate, round(floor-.64*h)
        if power:
            pygame.draw.ellipse(dst,INK,ring)
            pygame.draw.ellipse(dst,color,ring,k*2)
            for j in range(8):
                a = scene.anim*2+j*pi/4
                pygame.draw.circle(dst,LIGHT,(gate+.17*h*power*cos(a),ring.centery+.69*h*power*sin(a)),k)
        allowed = dst.get_rect()
        if sign>0:
            allowed.right = gate
        else:
            allowed.left = gate
        dst.set_clip(clip.clip(allowed))
        try:
            progress = transfer if i==0 else 1-transfer
            if progress < .92:
                ax = gate+sign*h*(progress-.5)*1.2
                if not i:
                    ax += scene.x-home
                hit = draw_actor(dst,scene,ax,floor,scale=h/scene.current_height(),
                                 facing=-sign if leaving else sign,angle=scene.spin,
                                 outfit=d.settings["costume"] if d.settings["costume"]!="auto" else d.costume,
                                 expression="surprised" if .25<transfer<.75 else None,
                                 stride=sin(scene.anim*14) if leaving or d.index in (0,2,5) or 0<transfer<.5 else 0)
                hits.append(hit.clip(allowed))
            if i==0 and reply and d.settings["clones"]:
                # A very small copy comes out to demand its other half back.
                peek = ease(reply,.1,.34)*(1-ease(reply,.74,.91))
                draw_actor(dst,scene,gate+side*h*(.2-.62*peek),floor,clone=True,
                           scale=.42*h/scene.current_height(),facing=-side,outfit="tie",expression="rage")
        finally:
            dst.set_clip(clip)
        if power:
            pygame.draw.line(dst,color,ring.midtop,ring.midbottom,k)
    hits.sort(key=lambda r: r.w*r.h, reverse=True)
    scene.stage_rect = hits[0]
    scene.other_half = hits[1] if len(hits)>1 and hits[1] else None
    return scene.stage_rect.centerx, round(floor-1.41*h)
