"""Small stage primitives. Props, particles and actors belong to the current frame."""
from functools import lru_cache
import json
import math
import pygame
from aregagochi import config
from aregagochi.core.catalog import WARDROBE

@lru_cache(maxsize=1)
def atlas():
    folder=config.ASSETS_DIR/"stage"
    return pygame.image.load(str(folder/"props.png")),json.loads((folder/"index.json").read_text(encoding="utf8"))

@lru_cache(maxsize=256)
def icon(symbol):
    sheet, keys=atlas()
    i=keys.index(symbol)
    return sheet.subsurface((i%16*48,i//16*48,48,48))

def stamp(surface,img,x,y,angle=0,scale=1,alpha=255):
    if angle or scale!=1:
        img=pygame.transform.rotozoom(img,angle,max(.05,scale))
    if alpha<255:
        img=img.copy()
        img.set_alpha(max(0,int(alpha)))
    surface.blit(img,img.get_rect(midbottom=(round(x),round(y))))

def costume(surface,key,x,y,height):
    if key=="auto":return
    unit=max(1,round(height/28))
    x,y=int(x),int(y)
    top=y-int(height*.88)
    navy=(55,65,93); gold=(243,189,87); cloth=(120,84,137)
    def poly(points,color):
        pygame.draw.polygon(surface,color,[(x+dx*unit,top+dy*unit) for dx,dy in points])
    if key=="beach":
        poly([(-7,1),(-3,-3),(4,-3),(7,1)],gold)
        pygame.draw.line(surface,cloth,(x-6*unit,top),(x+6*unit,top),unit)
    elif key=="santa":
        poly([(-5,1),(-1,-5),(6,-1),(3,-1)],(192,63,64))
        pygame.draw.circle(surface,(235,230,214),(x+6*unit,top-unit),unit)
    elif key=="glasses":
        for dx in (-5,1):
            pygame.draw.rect(surface,navy,(x+dx*unit,top+5*unit,4*unit,2*unit))
        pygame.draw.line(surface,navy,(x-unit,top+5*unit),(x+unit,top+5*unit),unit)
    elif key=="tie":
        poly([(-1,12),(1,12),(2,18),(0,20),(-2,18)],(180,68,64))
    elif key in ("robe","cloak","doctor","night"):
        poly([(-5,12),(0,14),(-2,21),(-7,21)],cloth if key!="doctor" else (215,225,221))
        poly([(5,12),(0,14),(2,21),(7,21)],navy if key!="doctor" else (215,225,221))
        if key=="night":
            poly([(-5,1),(0,-4),(7,0),(2,0)],navy)
            pygame.draw.circle(surface,gold,(x+7*unit,top),unit)
    elif key=="space":
        pygame.draw.ellipse(surface,(207,221,224),(x-8*unit,top-3*unit,16*unit,16*unit),unit)
        pygame.draw.rect(surface,navy,(x-3*unit,top+14*unit,6*unit,3*unit))
    elif key=="helmet":
        pygame.draw.ellipse(surface,gold,(x-6*unit,top-4*unit,12*unit,7*unit))
        pygame.draw.rect(surface,gold,(x-7*unit,top+unit,14*unit,unit))
    else:
        hats={"pirate":([(-7,1),(-5,-3),(0,-1),(5,-3),(7,1)],navy),
              "cowboy":([(-8,0),(-4,1),(-3,-4),(3,-4),(4,1),(8,0),(6,3),(-6,3)],(154,100,63)),
              "wizard":([(-6,1),(0,-9),(5,1)],cloth),
              "chef":([(-5,2),(-6,-3),(-2,-5),(1,-4),(4,-5),(6,-2),(4,2)],(233,230,214))}
        if key in hats:poly(*hats[key])


def draw(surface,scene,d,event,settings):
    phase,length=d.beats[d.index]
    cueindex=min(len(event.actions)-1,max(0,(d.index-1)//2))
    cue=event.actions[cueindex]
    t=d.elapsed/length
    # The pause holds the result of each action, independent of frame rate.
    p=min(1,t*1.35) if phase=="line" else 1 if phase in ("pause","bow","exit") else 0
    p=p*p*(3-2*p)
    wave=math.sin(p*math.pi)
    wiggle=math.sin(d.now*6)
    direction=1 if scene.facing>=0 else -1
    n=event.number
    x,y=scene.x,scene.y
    w,h=surface.get_size()
    height=scene.current_height()
    px,py=x+direction*(height*.55+18),y-3
    angle=rot=0
    scale=ps=1.
    alpha=255
    prop=icon(event.icon)
    sprite=scene.portrait()
    if cue in ("descend","launch","ascend","ceiling","levitate"):
        dist=max(50,h*.44)
        y-=dist*((1-p) if cue=="descend" else p)
        py=y-height*.8 if event.number in (22,23,34,37) else y
        px=x
        if cue=="ceiling": angle=180
    if cue in ("ride","race","dash","slide","crawl","back","flee","through","sneak","tease","brake","roll","pull","cling","kick"):
        x+=direction*min(w*.34,260)*(wave if cue=="back" else p)
        if cue in ("ride","crawl","dash"):
            px,py=x,y+6
            y-=18
    if cue in ("flip","roll","trip","invert","turn","sleep","sit","bow","recoil"):
        angle={"flip":360,"roll":360,"trip":82,"invert":180,"sleep":80,"sit":14,"bow":18,"turn":-18,"recoil":-27}[cue]*p
    if cue in ("jump","bounce","dance","run","punch","stretch","strain","point","tap","sip","bite","press","inspect","search","stare","watch","guard"):
        y-=abs(math.sin(p*math.pi*(3 if cue in ("bounce","dance","run") else 1)))*(45 if cue in ("jump","bounce") else 9)
        angle=10*wave*direction
    if cue in ("grow","shrink","compress","mini"):
        scale=1+p*(1 if cue=="grow" else -.5)
    if cue in ("warp","peekout","hide","fade"):
        alpha=255*(1-wave if cue in ("warp","hide") else max(.12,p))
        if cue=="warp" and p>.5: x+=direction*120
        if cue=="peekout": y+=height*(1-p)
    if cue in ("cast","pass","serve","lift","drop","draw","unveil","open","unfold","unroll","unroll","pack","carry","blow","brake"):
        px+=direction*wave*36
        py-= (1-p if cue=="drop" else p if cue=="lift" else wave)*55
        rot=wave*25
    if cue in ("spin","wave","sweep","strum","spray","pour","sway","stamp","scan","shake","snap","rain","paint","spark"):
        rot=wiggle*(28 if cue!="spin" else 140)
        px+=direction*wiggle*12
    if cue in ("inflate","fill","install","meter","stack","pile","compress"):
        ps=.35+p
    if cue in ("burst","snap","bite") and p>.7: ps=.25
    if cue=="beam":
        pygame.draw.polygon(surface,(87,124,75),[(px,y-height-38),(px-26,y),(px+26,y)])
        py=y-height-30
    if cue in ("flash","smoke","spark","burst","spray","rain","blow","cool"):
        for i in range(12):
            a=i*math.tau/12
            r=10+((d.now*30+i*3)%48)
            pygame.draw.circle(surface,(178,174,168) if cue=="smoke" else (242,193,80),
                               (round(px+r*math.cos(a)),round(py-26+r*math.sin(a))),3)
    if cue in ("type","meter","install","count","vote","stamp"):
        rect=pygame.Rect(px-36,py-68,78,19)
        pygame.draw.rect(surface,(40,46,60),rect)
        word={"type":"$ _","meter":f"{int(p*99)}%","install":"[ "+("="*int(p*6))+" ]",
              "count":str(int(p*8)),"vote":"+1","stamp":"ПРИНЯТО"}[cue]
        surface.blit(scene.font_small.render(word,True,(230,229,168)),rect.topleft)
    if cue in ("juggle","stack","pile"):
        for i in range(3):
            stamp(surface,prop,px+20*i,py-abs(math.sin(d.now*3+i))*40 if cue=="juggle" else py-i*13,scale=.55)
    if n in (25,39):
        threshold=scene.x+direction*height*.65
        if cue in ("through","double") or phase=="exit":
            along=p if cue=="through" else 1.
            x=scene.x+direction*height*along
            alpha=255*(1-along) if n==25 else 255
        px,py=threshold,scene.floor_y()
    if n==26:
        px=x
        pygame.draw.rect(surface,(109,117,129),(x-height*.48,y-height*1.18,height*.96,height*1.18),3)
    if n==43:px,py=scene.x+direction*height*.7,scene.floor_y()
    if n in (45,46,47,48) and cue in ("ride","dash","crawl"):
        ps=max(1.,height/55)
        px=x
        y-=height*.12
    if n==50 and cue=="pull":
        px=scene.x+direction*min(260,w*.34)
    if n in (22,23,28,37):
        y=scene.floor_y()-(1-p)*max(0,scene.floor_y()-height) if cue=="descend" else scene.floor_y()
        px,py=x,y-height*.75
    if n in (32,33,105):
        px,py=x,scene.floor_y()
        ps=max(1.,height/38)
        if cue=="hide":y=scene.floor_y()+height*.4
        if cue=="jump":y-=height*wave
    if n in (41,42,49):y-=height*.46*wave
    if n==44:
        pygame.draw.ellipse(surface,(113,172,208),(x-40,scene.floor_y()-14,80,12),3)
    if n==51:
        y=scene.floor_y()-height*(p if not cueindex else 1)-wiggle*2
    if n==52:
        y=scene.floor_y()-(scene.floor_y()-height)*(p if not cueindex else 1)
        angle=180*(p if not cueindex else 1)
        x+=direction*min(180,w*.25)*(p if cueindex else 0)
    if n in (53,56,57):
        if n==53:
            pygame.draw.lines(surface,(195,170,126),False,[(x+(-1)**i*12,scene.floor_y()-i*(2+2*wave)) for i in range(8)],3)
        else:
            pygame.draw.rect(surface,(130,183,205),(x-44,scene.floor_y()-4,88,6))
    if n==59:
        for i in range(4):
            stamp(surface,prop,px+(i%2)*20+wiggle*(i+1),py-i//2*16,scale=.6)
    if n==60:scale=1+(p if not cueindex else 1-p)*1.2
    if n in (96,22):px,py=x,y-height*.65
    if n==145:angle=12; px,py=x,y-height*.25
    if n==160 and phase in ("line","pause"):
        x=x+(w if direction<0 else -w)*(.6*wave)
    if n==174:
        pygame.draw.polygon(surface,(129,119,70),[(px,py-15),(px+direction*65,py-45),(px+direction*65,py)])
    if n==34:
        px,py=x,y-height*.85
        ps=(1-p) if cue=="burst" else 1.
    if n==142 and phase=="line":
        x=(0 if direction==1 else w)+direction*height*(p-.35)
    if n==172 or n==161:
        angle+=2*math.sin(d.now*.8)
    if n==191 and cue=="pack":px,py=x+direction*height*.4,y
    if sprite is not None:
        count=min(settings["clones"],event.clones)
        for i in range(count):
            distance=height*.65+28+i*min(48,w*.06)
            cx=x+direction*distance
            cy=scene.floor_y()
            cs=.43
            if cue in ("scatter","race","recoil"):
                cx+=(1 if i%2 else -1)*p*100
            if cue in ("dance","bounce","line","gather","queue","pair","double","pass","mini"):
                cy-=abs(math.sin(d.now*4+i))*5
            if cue=="beam": cy-=p*height*.8
            if cue=="mini" or event.number==188: cs=.22+.08*i
            if cue=="tug":
                pygame.draw.line(surface,(181,139,84),(x,y-16),(cx,cy-16),3)
                cx+=wiggle*10
            if i==0 and n in (55,91,105,181,182,186,187,189,198):
                cy-= (1-p if n==182 else p)*height*.7
                if n==189:cs=1.65
                if n==187:cs=.27
            rotation=0
            if n==79:rotation=math.sin(d.now*(2+i)+i)*16
            if n==80:cx+=direction*math.sin(d.now*(1+i*.12))*45
            if n==82:cx+=(1 if i<2 else -1)*15;rotation=(-1 if i<2 else 1)*10
            if n==90:cx+=(1 if i%2 else -1)*p*(60+i*35)
            if n==70 and i==0:cx+=direction*wave*100
            if n==189 and i:cs=.25
            stamp(surface,sprite,cx,cy,rotation,cs)
            if n in (73,76,87,190,198):
                costume(surface,("chef" if n==73 and i==0 else "cloak" if n==190 else "glasses" if i==0 else "tie"),cx,cy,height*cs)
        if cue=="shadow":
            shadow=sprite.copy()
            shadow.fill((75,79,92),special_flags=pygame.BLEND_RGB_MULT)
            stamp(surface,shadow,x+direction*height*.65,y)
        if cue in ("watch","tease","flee") and settings["cursor"]:
            mx,my=scene._mouse_pos()
            if abs(mx-x)<height and abs(my-y)<height:
                x+=(-1 if mx>x else 1)*min(70,height/2)*wave
        stamp(surface,sprite,x,y,angle,scale,alpha)
    else:
        scene._draw_pet(surface)
    from aregagochi.ui.business import draw as draw_business
    draw_business(surface,scene,event,cueindex,p,x,y,direction,height,d.now)
    if n not in (25,39,102):
        stamp(surface,prop,px,py,rot,ps)
    costume(surface,settings["costume"] if settings["costume"]!="auto" else d.costume,x,y,height)
    return round(x),round(y-height*scale)
