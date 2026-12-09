"""Blocking for interactions that need a second object or a second performer."""
import math
import pygame
from aregagochi.ui.chaos import icon, stamp

def draw(surface, scene, event, beat, p, x, y, direction, size, now):
    n=event.number
    hand=x+direction*size*.35
    other=hand+direction*100
    floor=scene.floor_y()
    def prop(symbol,px,py,k=.8,angle=0):
        stamp(surface,icon(symbol),px,py,angle,k)
    def word(text,px,py):
        label=scene.font_small.render(text,True,(255,234,170),(54,43,49))
        surface.blit(label,label.get_rect(center=(round(px),round(py))))
    if n in (2,4,6,7,13,14,15,17,18):
        text={2:"KERNEL PANIC",4:"Арыг OS   [ Установить ]",6:"RAM",7:"0% → 0%",13:f"Удаление: {int(p*100)}%",14:"Лицензия истекла",15:"REBOOT",17:"$ где тапки",18:"адекватность: пакет не найден"}[n]
        word(text,other,floor-54)
    if n==16:prop("🥪",other,floor-36*p)
    if n in (22,23,34,37):
        pygame.draw.line(surface,(173,158,144),(hand,y-size*.4),(x,y-size-10),2)
        if n==37:pygame.draw.line(surface,(180,150,119),(x,0),(x,y-size//2),3)
    if n in (25,36,39,102):
        doorx=scene.x+direction*size*.65
        rect=pygame.Rect(doorx-20,floor-size,40,size)
        if n==36:pygame.draw.ellipse(surface,(111,104,102),(doorx-35,floor-7,70,9))
        else:
            pygame.draw.rect(surface,(127,96,78),rect,4)
            pygame.draw.rect(surface,(95,137,142) if n==39 else (107,78,56),
                             (rect.x,rect.y,max(3,int(36*(1-p if beat else .4+.6*p))),rect.height))
    if n==186:
        prop("⌛",other,floor-size*.25,.45)
    if n==83:
        pygame.draw.rect(surface,(182,192,187),(other+direction*55,floor-36,26,36),2)
    if n==194:
        prop("🎟️",other,floor-size*.45,.45)
    if n==26:word("ЭТАЖ "+str(round((1-p)*8)),other,floor-size)
    if n in (45,46,47,48):
        if n==48:prop("🧳",other,floor)
        pygame.draw.line(surface,(130,123,115),(x-42,floor),(x+42,floor),2)
    if n==50:pygame.draw.line(surface,(176,78,69),(other,floor-25),(hand,y-size*.5),1)
    if n==51:prop("🥾",other,floor)
    if n in (54,55,91,105,181,182,186,187,189,198):
        lift=(p if n!=182 else 1-p)*size*.7
        if n==91:pygame.draw.line(surface,(190,175,147),(hand,y-size*.65),(other,floor-lift),1)
        if n==55:prop("🏋️",other,floor-lift if beat else floor)
        if n==186:prop("🕶️",other,floor-lift-24,.45)
    if n in (67,69,70,71,72,73,74,75,76,77,78,79,80,81,83,84,85,86,87,88,89,90):
        item={67:"🗳️",69:"📋",70:"🧳",71:"📈",72:"💸",73:"🍽️",74:"🎟️",75:"🧮",76:"📚",77:"📝",78:"🥁",79:"🪩",80:"🏁",81:"🏅",83:"⚽",84:"💍",85:"🪞",86:"🧸",87:"🎫",88:"🚩",89:"📜",90:"🚧"}[n]
        travel=(.5+.5*math.sin(now*2)) if n in (73,77,78,83,84) else p
        prop(item,other+direction*65*travel,floor-10-(abs(math.sin(now*3))*28 if n in (81,83) else 0),.60)
        if n==67:word("ЗА СОН",other,floor-size*.6)
        if n==71:pygame.draw.lines(surface,(105,184,124),False,[(other,floor-40),(other+20,floor-55),(other+32,floor-50),(other+50,floor-78)],3)
        if n==73:prop("👨‍🍳",other,floor-size*.45,.48)
        if n==78:prop("🎷",other+direction*55,floor-10,.5)
    if n in (98,99,100,101,104,110,111,112,113,114,115,116,117,118,120):
        if n in (98,99):
            for i in range(4):
                prop("📄",other+direction*(1-p)*i*22,floor-i%2*4,.25*(1-p) if n==98 else .28)
        if n in (100,101):
            for i in range(1+int(p*7)):
                pygame.draw.rect(surface,(173,111+10*(i%3),78),(other+(i%4)*13,floor-10-10*(i//4),12,9))
        if n==104:prop("🍕",hand,floor-70-abs(math.sin(now*4))*40,.4)
        if n==110:pygame.draw.rect(surface,(111,187,139),(other,floor-35,max(2,int(14*p)),max(2,int(14*p))))
        if n==111:pygame.draw.line(surface,(234,202,137),(x,floor-8),(other,floor-8),4)
        if n==112:word("2 + 2 = "+("4" if beat else "?"),other,floor-42)
        if n==113:prop("☕",other,floor);pygame.draw.line(surface,(152,102,65),(other,floor-42),(other,floor-25),3)
        if n==115:prop("🕯️",other,floor-15)
        if n in (116,118):pygame.draw.rect(surface,(100,117,128),(other-28,floor-65,55,65),4)
        if n==117:word("ВОЗДУХ · 1 ₽",other,floor-54)
        if n==120:pygame.draw.rect(surface,(173,57,69),(min(x,other),floor-8,abs(other-x)*p,8))
    if n in (121,123,125,126,134,137,140):
        symbol={121:"📦",123:"🧱",125:"🧬",126:"💻",134:"🖌️",137:"☕",140:"🎁"}[n]
        prop(symbol,other,floor-10*p)
    if n==156:prop("🃏",other,floor-50*abs(math.sin(now*2)),.65,360*p)
    if n in (162,165,171,173,175):
        if n in (171,173,175):prop("🛏️",other,floor)
        if n==162:word("07:00" if not beat else "07:05",other,floor-45)
        if n==165:prop("🥪",hand,y-size*.52,.6*(1-.7*p))
    if n in (183,184,188,190,192,193,194,195,196,199,200):
        if n in (183,184):prop("🚩",other,floor);prop("🚩",other+direction*70,floor,.65)
        if n==190:prop("🧥",other,floor-10,.65)
        if n==192:prop("💸",other,floor-18*(1-p))
        if n==193:prop("⚽",other,floor-abs(math.sin(now*3))*80)
        if n==194:pygame.draw.line(surface,(177,48,54),(x,floor),(other+direction*100,floor),8)
        if n==195:prop("🏅",hand,y-size*.4)
        if n==196:prop("💻",other,floor+25*(1-p))
        if n==199:prop(("🛸","🥁","🧳")[min(2,beat)],other,floor-abs(math.sin(now*4))*45)
        if n==200:prop("☕",other,floor)
