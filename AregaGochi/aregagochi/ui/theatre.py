"""Draw small pixel-stage productions next to the original, in overlay coordinates."""
import math
import pygame

from aregagochi.core.visits import PLAYS
from aregagochi.ui.actor import draw_actor

PAPER = (245, 228, 186)
INK = (56, 42, 44)
WOOD = (130, 79, 49)
RED = (202, 69, 72)
GOLD = (243, 184, 63)
BLUE = (87, 112, 172)


def placard(surface, font, text, x, y):
    label = font.render(text, True, INK)
    board = label.get_rect(center=(x, y)).inflate(8, 5)
    pygame.draw.line(surface, WOOD, board.midbottom, (x, board.bottom+15), 3)
    pygame.draw.rect(surface, PAPER, board)
    pygame.draw.rect(surface, WOOD, board, 2)
    surface.blit(label, label.get_rect(center=board.center))


def stage(surface, scene, visit):
    kind = visit.kind
    phase, length = visit.beats[visit.index]
    beat = max(0, (visit.index-1)//2)
    t = scene.anim
    x, y = map(int, (scene.x, scene.y))
    h = scene.current_height()
    # Place the ensemble on the side with room. Actors enter in sequence.
    side = 1 if x < surface.get_width()/2 else -1
    size = max(18, min(54, surface.get_width()//10, h//2))
    step = size + 8
    font = scene.font_small
    head = y-h
    if visit.period in (0, 1, 5):
        pygame.draw.polygon(surface, BLUE, [(x-h//5,head+8),(x,head-12),(x+h//3,head+4)])
        pygame.draw.circle(surface, PAPER, (x+h//3,head+4), 4)
    if kind in PLAYS:
        outfits = {
            "court": ("cloak","glasses","tie","detective"),
            "strike": ("helmet","auto","chef","tie"),
            "revolt": ("tie","pirate","cowboy","doctor"),
            "parade": ("game","tie","helmet","night"),
            "funeral": ("glasses","cloak","tie","robe"),
            "heist": ("detective","glasses","pirate","auto"),
        }[kind]
        for i in range(min(4,visit.settings["clones"])):
            px = x+side*(h//2+step*(i+.5))
            if phase == "enter":
                px -= side*step*(1-visit.elapsed/length)*(i+1)
            elif phase == "exit":
                px -= side*step*(visit.elapsed/length)*(i+1)
            bounce = abs(math.sin(6*t+(i if beat >= 1 else 0))) if kind == "parade" else 0
            cy = y-int(10*bounce)
            if kind == "court" and i == 0:
                cy -= 12
            cx = int(px)
            if kind == "strike" and beat >= 3:
                cx += int(side*(i+1)*visit.elapsed*2)
            if kind == "parade" and beat == 2 and i == 3:
                cx -= int(side*step*3*min(1,visit.elapsed/2))
            if kind == "revolt" and beat == 1 and i:
                cx -= int(side*i*step*.5*(1-math.cos(t*2))*.5)
            walk = phase in ("enter", "exit") or kind == "parade"
            stride = math.sin(t*13+i*1.6) if walk else 0
            speaking = phase == "line" and beat % 4 == i
            draw_actor(surface, scene, cx, cy, outfit=outfits[i], facing=side if phase=="enter" else -side,
                       scale=size/h, stride=stride, angle=(7 if speaking else 2)*math.sin(t*4+i),
                       expression="blink" if (t+i*.73)%4 < .12 else None, clone=True)
            top = cy-size
            if kind == "strike":
                if beat < 3:
                    placard(surface, font, ("СОН!", "RAM!", "ОБЕД!", "8 ЧАСОВ!")[i], cx, top-22-(i%2)*18)
                else:
                    pygame.draw.rect(surface, WOOD, (cx-10,cy-8,20,5))
                    for dx in (-8,6):
                        pygame.draw.line(surface, WOOD, (cx+dx,cy-6),(cx+dx,cy+2),3)
            elif kind == "court" and i == 1:
                pygame.draw.rect(surface, WOOD,(cx-size//2,cy-14,size,4))
                if beat == 2:
                    pygame.draw.ellipse(surface,BLUE,(cx-9,cy-23,18,8))
            elif kind == "court" and i == 0:
                pygame.draw.rect(surface, WOOD,(cx-size//2,cy-12,size,20))
                lift = int(7*abs(math.sin(t*5))) if beat >= 2 else 0
                pygame.draw.line(surface, GOLD,(cx,cy-18),(cx+12,cy-25-lift),3)
                pygame.draw.rect(surface, WOOD,(cx+8,cy-30-lift,12,7))
            elif kind == "revolt":
                if i == 0:
                    pygame.draw.rect(surface, BLUE,(cx-14,cy-18,28,18))
                    pygame.draw.line(surface, INK,(cx-7,cy-15),(cx+7,cy-15),2)
                    if beat >= 2:
                        pygame.draw.polygon(surface,GOLD,[(cx,top-10),(cx+15,top),(cx-15,top)])
                elif beat <= 1:
                    pygame.draw.rect(surface,PAPER,(cx,top+int(t*12)%12,8,10))
            elif kind == "parade" and i == 1:
                pygame.draw.ellipse(surface, RED,(cx-14,cy-14,28,14))
                pygame.draw.line(surface,PAPER,(cx,cy-12),(cx+8,cy-22-int(5*bounce)),3)
            elif kind == "funeral":
                if i == 0:
                    pygame.draw.circle(surface,(74,133,85),(cx,top),13,5)
                    for dx,dy in [(-10,-6),(8,-8),(2,10)]:
                        pygame.draw.circle(surface,RED,(cx+dx,top+dy),3)
                if i == 2:
                    pygame.draw.rect(surface,PAPER,(cx,cy-16,15,12))
                    pygame.draw.line(surface,WOOD,(cx+6,cy-10),(cx+6+int(3*math.sin(t*5)),cy-23),2)
            elif kind == "heist":
                hand = x+side*(h//2+step*(.5+min(3,beat)))
                if i == 0:
                    pygame.draw.circle(surface,GOLD,(int(hand),top+7),10,4 if beat < 2 else 0)
                if beat >= 2 and i == 1:
                    pygame.draw.circle(surface,PAPER,(cx,top),8,1)
    elif kind == "joke":
        mic = (x+side*(h//2+10),y-h//2)
        pygame.draw.line(surface,WOOD,mic,(mic[0],y),3)
        pygame.draw.circle(surface,INK,mic,6)
        pygame.draw.line(surface,WOOD,(mic[0]-8,y),(mic[0]+8,y),3)
        if beat >= 2:
            pygame.draw.line(surface, RED, (mic[0]-6,mic[1]+5),(mic[0]+6,mic[1]-5),2)
        elif phase == "pause":
            # A cough in the microphone sends two rings across the empty room.
            radius = 4+int((t*8)%12)
            pygame.draw.circle(surface,GOLD,(mic[0],mic[1]),radius,1)
    elif kind in ("monitor","resign","greeting","gift"):
        px = x+side*h//3
        if kind == "monitor":
            pygame.draw.line(surface,WOOD,(px,y-h//3),(px,head),3)
            pygame.draw.polygon(surface,PAPER,[(px,head),(px+side*24,head+int(4*math.sin(t*4))),(px+side*23,head+13),(px,head+12)])
        elif kind == "gift":
            pygame.draw.rect(surface,RED,(px-12,y-19,24,19))
            pygame.draw.rect(surface,GOLD,(px-2,y-19,4,19))
            pygame.draw.rect(surface,RED,(px-14,y-23-(12 if beat else 0),28,4))
        elif kind == "resign":
            placard(surface,font,"УВОЛЕН?" if not beat else "ОТКАЗ",px,y-h//2)
        else:
            pygame.draw.circle(surface,GOLD,(px,y-15),5,2)
            pygame.draw.line(surface,GOLD,(px+4,y-15),(px+17,y-15),3)
            pygame.draw.line(surface,GOLD,(px+14,y-15),(px+14,y-10),3)
