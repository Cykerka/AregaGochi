"""Choreography for reactions. All performers share the same local timeline."""
import math
import pygame
from aregagochi.ui.actor import draw_actor, gear, INK, LIGHT, GOLD, RED, MINT, SHADE


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def cloud(surface, x, y, size, t, strength):
    # Build a single scalloped silhouette, then light its turbulent upper edge.
    r = size * strength
    if r < 3:
        return
    cy = y - size*.49
    puffs = [(round(x),round(cy),max(2,round(r*.43)))]
    for i in range(10):
        a = i*math.tau/10 + t*3
        pulse = math.sin(i*4.1+13*t)
        centre = (round(x + math.cos(a)*r*(.46+.05*pulse)),
                  round(cy + math.sin(a)*r*.22))
        puffs.append((*centre,max(2,round((.25+.06*pulse)*r))))
    for color, inset, lift in ((INK,0,0), ("#bda1a2",3,0), ("#e5d6c2",5,.04), (LIGHT,8,.07)):
        for px, py, radius in puffs:
            if radius > inset:
                pygame.draw.circle(surface,color,(px,py-round(r*lift)),radius-inset)
    for i in range(3):
        a = t*6+i*2.1
        rect = pygame.Rect(0,0,r*.55,r*.38)
        rect.center = round(x+r*.26*math.cos(a)), round(cy+r*.08*math.sin(a))
        pygame.draw.arc(surface,"#be9590",rect,a,a+1.9,max(1,int(r*.017)))
    for i in range(5):
        a = i*1.9+t*2
        r = size*strength*(.6+.45*((t*2+i*.23)%1))
        px, py = x+math.sin(a)*r, y-size*.34-abs(math.cos(a))*r
        radius = size*.075*strength
        star = [(px+math.cos(j*.628+a)*radius*(.4 if j%2 else 1),
                 py+math.sin(j*.628+a)*radius*(.4 if j%2 else 1)) for j in range(10)]
        pygame.draw.polygon(surface, GOLD if i%2 else RED, star)
        pygame.draw.lines(surface, INK, True, star, 2)


def clone_battle(surface, scene, player, clock, u, edge, size, count):
    """The middle silent beat drives the chase, collision and staggered landings."""
    d, side = player.director, player.side
    w, h = surface.get_size()
    floor = scene.floor_y()
    size = min(size, w / 5.6, h / 2.5)
    scale = size / scene.current_height()
    action = u if d.index == 3 else float(d.index > 3)
    chase = ease(action / .45)
    run = math.sin(math.pi * chase)
    arena = w*(.5+.03*side)
    x = scene.x + (arena-player.home)*chase*edge
    clash = ease((action-.41)/.09) * (1-ease((action-.64)/.13)) if count else 0.
    step = math.sin(clock*18)
    outfits = ("pirate", "miner", "cowboy", "chef", "artist", "helmet")
    ranks = max(1, (count+1)//2)
    spacing = min(size*.58, (w*.47-size*.28)/ranks)
    hat_airborne = count > 1 and .44 < action < .69
    for i in reversed(range(count)):
        direction = side if i%2 else -side
        rank = i//2
        # Opposing teams run from opposite edges and jump into the scrum.
        entry = -size if direction > 0 else w+size
        arrive = ease((clock-.5-i*.13)/1.25)
        charge = ease((action-.04-i*.022)/.38)
        slot = spacing*(rank+1)
        room = max(0., (player.home if direction > 0 else w-player.home) - size*.24)
        team_size = ranks if i%2 == 0 else count//2
        wait = x-direction*min(spacing, room/team_size)*(rank+1)
        cx = entry + (wait-entry)*arrive
        cx += (x-direction*size*.12-cx)*charge
        # Launch the outermost pair first so the nearer pair never crosses it.
        delay = (ranks-1-rank)*.064 + (i%2)*.024
        flight = max(0., min(1., (action-.55-delay)/.28))
        bounce = 4*flight*(1-flight)
        cx -= direction*(slot-size*.12)*ease(flight)
        cx = entry+(cx-entry)*edge
        gait = math.sin(clock*16-i*1.7)
        moving = max(1-arrive, run, 1-edge)
        jump = .42*math.sin(math.pi*charge) + (.63+.33*rank)*bounce
        cy = floor-size*(jump+.05*abs(gait)*moving)
        tilt = -direction*(gait*7*moving+360*ease(flight))
        if bounce:
            radius = max(2,round(size*.16*(1-.5*bounce)))
            pygame.draw.ellipse(surface, SHADE, (cx-radius,floor-radius*.2,2*radius,max(2,radius*.2)))
        draw_actor(surface, scene, cx, cy, scale=scale*.52, stride=gait*moving,
                   angle=tilt, facing=direction, clone=True, support="floor",
                   expression="surprised" if flight else "rage", outfit="auto" if i == 1 and hat_airborne else outfits[i])
    # Keep the original visible until the dust actually covers him.
    stride = step*max(run, 1-edge)
    hit = draw_actor(surface, scene, x, floor-size*.07*abs(stride),
                     scale=scale, stride=stride, support="floor",
                     outfit=d.settings["costume"], facing=side if d.index<4 else -side,
                     angle=-side*(12*run+6*clash*step), startled=action>0,
                     squash=.15*clash, alpha=round(255*(1-ease((clash-.55)/.45))))
    if clash:
        cloud(surface, x, floor, size*.92, clock, clash)
        # A helmet tumbles out of the dust and lands back on its owner.
        if hat_airborne:
            f = (action-.44)/.25
            hat = gear("helmet", 0)
            hat = hat.subsurface(hat.get_bounding_rect())
            hat = pygame.transform.rotozoom(hat, side*360*f, size*.52/52)
            center = (round(x+side*size*(f-.5)), round(floor-size*(.53+3.8*f*(1-f))))
            surface.blit(hat, hat.get_rect(center=center))
        for i in range(3):
            f = (action-.47-i*.055)/.18
            if 0 < f < 1:
                # A short fan of impact rays, scaled to the actor.
                for j in range(5):
                    angle = .4+j*.58+i*.11
                    def point(r):
                        return (round(x+size*r*math.cos(angle)),
                                round(floor-size*(.5+r*math.sin(angle))))
                    start, end = point(.77+.45*f), point(.77+.45*f+.3*math.sin(math.pi*f))
                    pygame.draw.line(surface, GOLD if i%2 else LIGHT, start, end, max(1,round(size*.035)))
    return round(x), min(hit.top, round(floor-size*1.23))


def camera(surface, x, floor, size, side, tip, tick):
    unit = max(1, round(size/52))
    def point(a,b):
        return round(x+side*unit*(a+tip*b*.34)), round(floor-unit*(b-tip*abs(a)*.45))
    for foot in (-12,0,12):
        pygame.draw.line(surface,INK,point(0,26),point(foot,0),unit*3)
        pygame.draw.line(surface,"#778193",point(0,26),point(foot,0),unit)
    def block(a,b,w,h,color):
        pygame.draw.polygon(surface,color,[point(a,b),point(a+w,b),point(a+w,b+h),point(a,b+h)])
    block(-13,22,26,17,INK)
    block(-11,24,22,13,SHADE)
    block(-9,26,9,8,INK)
    block(-8,27,7,6,"#74bad6")
    block(11,26,7,9,INK)
    block(17,24,5,13,INK)
    block(19,25,2,11,MINT)
    block(4,31,4,3,RED if int(tick*3)%2 else LIGHT)
    for a in (-6,6):
        for radius,color in ((7,INK),(6,"#838a9a"),(4,SHADE)):
            pygame.draw.circle(surface,color,point(a,43),radius*unit)
        for i in range(3):
            theta = tick*5+i*math.tau/3
            pygame.draw.circle(surface,INK,point(a+3*math.sin(theta),43+3*math.cos(theta)),unit)


def mug(dst, x, y, size, side, sip, offer, clock):
    """A jointed sleeve, a two-tone enamel cup and two curls of steam."""
    unit = size/52
    k = max(1, round(unit))
    cx = x+side*size*(.45-.33*sip+.17*offer)
    cy = y-size*(.31+.14*sip+.08*offer+.008*math.sin(clock*4))
    hand = (cx-side*8*unit,cy)
    elbow = (x+side*size*.25,y-size*.28)
    for color, width in ((INK,8), (SHADE,6)):
        pygame.draw.line(dst,color,elbow,hand,width*k)
    for color, r in ((INK,4),(LIGHT,3),(SHADE,2)):
        pygame.draw.circle(dst,color,hand,r*k)
    for color, inset in ((INK,0),(MINT,1)):
        cup = pygame.Rect(0,0,max(2,round((14-inset*2)*unit)),max(2,round((12-inset*2)*unit)))
        cup.center = round(cx),round(cy)
        pygame.draw.rect(dst,color,cup,border_radius=2*k)
    pygame.draw.line(dst,LIGHT,cup.topleft,cup.topright,2*k)
    pygame.draw.line(dst,"#8b4829",(cup.left+k,cup.top),(cup.right-k,cup.top),k)
    pygame.draw.lines(dst,RED,False,[(cx-2*k,cy),(cx,cy+2*k),(cx+2*k,cy)],2*k)
    pygame.draw.circle(dst,INK,hand,3*k)
    pygame.draw.circle(dst,"#ffbc87",hand,2*k)
    for i in (-1,1):
        curl = [(cx+i*2*k+k*math.sin(clock*4+j*.8+i), cup.top-(3+j)*k) for j in range(6)]
        pygame.draw.lines(dst,LIGHT,False,curl,k)


def draw(surface, scene, player):
    d = player.director
    kind = d.kind
    phase, length = d.beats[d.index]
    t = d.elapsed
    u = t / length
    p = ease(u)
    beat = max(0, (d.index-1)//2)
    clock = sum(span for _, span in d.beats[:d.index]) + t
    x, y = scene.x, scene.y
    w,h = surface.get_size()
    size = min(scene.current_height(), h*.56, w*.34)
    scale = size / scene.current_height()
    side = player.side
    facing = -side if phase=="exit" else side
    edge = p if phase=="enter" else 1-p if phase=="exit" else 1
    stride = math.sin(clock*14) if phase in ("enter","exit") else 0
    lean = -side*stride*3
    outfit = d.settings["costume"]
    expression = None
    startled = False
    nod = math.sin(clock*3)
    count = min(6, d.settings["clones"])
    if kind == "watch":
        cursor = scene._mouse_pos() if d.settings["cursor"] else (-1,-1)
        look = 0 if cursor[0] < 0 else max(-1,min(1,(cursor[1]-h*.48)/max(1,h*.32)))
        # Never walk through the centre on the way to the edge.
        x = (0 if side>0 else w) + side*size*(-.65+.7*edge)
        y = h*.62 + size*.13 + size*.025*math.sin(clock*2)
        lean = -side*(18+4*look+3*math.sin(clock*1.7))
        if player.shy:
            x -= side*size*.29*player.glance
            lean += side*player.glance*9
            if player.glance>.64:
                expression = "surprised"
        stride = 0
        facing = side
    elif kind == "check":
        if phase == "line" and t < 1.25:
            f = t/.625 % 1
            y -= size*.32*4*f*(1-f)
            lean = side*7*math.sin(t*5)
        else:
            lean = 9*math.sin(clock*2)
    elif kind == "helmet":
        outfit = "helmet"
        if phase == "line":
            # Duck when the hand gets close again.
            mx, my = scene._mouse_pos()
            distance = math.hypot(mx-x, my-(y-size*.6))
            flinch = ease(1-distance/(size*1.25))
            lean = -side*(6*math.sin(clock*3)+19*flinch)
            nod -= 2*flinch
            startled = flinch > .3
    elif kind == "game":
        outfit = "game"
        if phase=="line":
            lean = side*9*math.sin(min(1,t*1.8)*math.pi)
    elif kind == "sax":
        outfit = "sax"
        if phase == "line" and beat == 0:
            swing = math.sin(t*5.7)
            lean = 11*swing
            y -= size*.055*abs(swing)
            stride = .65*swing
            for i in range(4):
                f = (t*.74+i/4)%1
                cx = x+side*size*(.46+.33*f+.08*math.sin(t*4+i))
                cy = y-size*(.4+.8*f)
                color = (MINT,GOLD,RED,LIGHT)[i]
                r = max(2,round(size*.036*(1-f*.7)))
                pygame.draw.ellipse(surface,color,(cx-r,cy-r,r*2,r+2))
                pygame.draw.lines(surface,color,False,[(cx+r-1,cy),(cx+r-1,cy-3*r),(cx+2*r,cy-2*r)],max(1,r//2))
    elif kind == "mob":
        return clone_battle(surface, scene, player, clock, u, edge, size, count)
    elif kind == "resolve":
        if phase!="enter":
            tip = ease(t*1.8) if d.index==3 else float(d.index>3)
            camera(surface,x+side*size*.65,y,size,side,tip,clock)
            startled = bool(tip)
            lean = side*12*tip
            if count and tip:
                cx = x+side*size*1.55
                draw_actor(surface,scene,cx,y,scale=scale*.48,clone=True,facing=-side)
                r = pygame.Rect(0,0,size*.38,size*.19)
                r.center = round(cx),round(y-size*.16)
                pygame.draw.rect(surface,INK,r)
                pygame.draw.line(surface,LIGHT,r.topleft,(r.right,r.top-int(size*.1*abs(math.sin(t*5)))),5)
                pygame.draw.line(surface,LIGHT,r.midleft,r.midright,2)
    elif kind == "butter":
        slip = ease((clock-1.7)*2)
        if phase=="exit":
            slip *= 1-p
        x += side*size*.56*slip
        lean = -side*81*slip
        y += size*.18*slip
        startled = slip > .4
        bx = x+side*size*(.33+.45*slip)
        by = scene.floor_y()-size*.3*(1-slip)
        r = pygame.Rect(0,0,size*.53,size*.28)
        r.midbottom = round(bx),round(by)
        pygame.draw.rect(surface,GOLD,r)
        pygame.draw.rect(surface,INK,r,3)
        label = scene.font_small.render("82,5%",True,INK)
        surface.blit(label,label.get_rect(center=r.center))
        if beat and count and phase!="exit":
            fall = ease((clock-6)*3)
            draw_actor(surface,scene,bx+side*size*.45,scene.floor_y(),scale=scale*.55,
                       clone=True,angle=80*side*fall, startled=fall>.2)
    elif kind == "notice":
        outfit = "tie"
        for i in range(min(2,count)):
            cx = x+side*size*(.85+i*.5)
            draw_actor(surface,scene,cx,y,clone=True,facing=-side,scale=scale*.5,
                       outfit="glasses",angle=14*beat)
        mx = x+side*size*.44
        pygame.draw.line(surface,SHADE,(mx,y),(mx,y-size*.52),4)
        pygame.draw.circle(surface,INK,(round(mx),round(y-size*.53)),9)
        pygame.draw.circle(surface,LIGHT,(round(mx-2),round(y-size*.54)),4)
    elif kind in ("editor","terminal","browser","tabs"):
        outfit = "detective" if kind in ("browser","tabs") else "glasses"
        if phase=="line":
            lean = -side*9*math.sin(math.pi*p)
    elif kind=="tea":
        sip = ease((u-.25)*5)*(1-ease((u-.62)*5)) if d.index==1 else 0.
        offer = ease(u*4)*(1-ease((u-.78)*5)) if d.index==3 else 0.
        lean = -side*(6*sip+9*offer)
        expression = "blink" if sip>.94 else None
    rect = draw_actor(surface,scene,x,y,outfit=outfit,facing=facing,angle=lean,scale=scale,
                      stride=stride,nod=nod,startled=startled,expression=expression)
    if kind == "tea":
        mug(surface, x, y, size, side, sip, offer, clock)
    return rect.centerx, min(rect.top, round(y-size*1.16))
