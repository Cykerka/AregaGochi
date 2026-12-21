"""Pixel-space wardrobe and articulated poses. Origin is the centre of the feet."""
from functools import lru_cache
import pygame

INK = "#241e32"
SHADE = "#414461"
LIGHT = "#faf1d9"
GOLD = "#ffc444"
OCHRE = "#ba6229"
RED = "#cb4055"
MINT = "#59e0bb"
SKIN = "#efaa78"


@lru_cache(maxsize=80)
def gear(key, beat):
    # Work on the original 38 × 52 pixel grid, padded for hats and instruments.
    art = pygame.Surface((78, 72), pygame.SRCALPHA)

    def box(x, y, w, h, color):
        pygame.draw.rect(art, color, (39+x, 18+y, w, h))

    def disc(x, y, r, color):
        pygame.draw.circle(art, color, (39+x, 18+y), r)

    def line(points, color, width=1):
        pygame.draw.lines(art, color, False, [(39+x,18+y) for x,y in points], width)

    def panel(points, color):
        coords = [(39+x,18+y) for x,y in points]
        pygame.draw.polygon(art, color, coords)
        pygame.draw.lines(art, INK, True, coords, 2)

    if key in ("doctor", "robe", "cloak", "night", "chef", "tie", "sax", "detective", "tux"):
        cloth = {"doctor":"#ecfff5", "chef":LIGHT, "cloak":"#782f5c", "night":"#535992",
                 "robe":"#805182", "detective":"#c48650"}.get(key, SHADE)
        for sign in (-1, 1):
            panel([(sign*11,30),(sign*6,30),(0,36),(sign,46),(sign*13,46)], cloth)
            line([(9*sign,31),(6*sign,35),(8*sign,36),(2*sign,41)], "#8894aa" if key=="doctor" else INK)
            box(sign*7-2,41,5,2,INK)
            box(sign*7-2,41,4,1,"#aaafca")
        for y in (38,42):
            box(0,y,2,2,GOLD)
    if key in ("sax","tie","detective"):
        panel([(-2,31),(2,31),(1,35),(3,39),(0,42),(-3,39),(-1,35)],RED)
    if key == "tux":
        panel([(-6, 29), (5, 29), (0, 40)], LIGHT)
        panel([(-6, 30), (0, 32), (6, 30), (6, 35), (0, 33), (-6, 35)], RED)
        disc(0, 32, 2, GOLD)
        panel([(-13, -10), (13, -10), (11, 5), (-11, 5)], SHADE)
        box(-9, -8, 2, 8, "#9195ae")
        box(-11, 0, 23, 4, RED)
        box(-17, 4, 35, 4, INK)
        box(-15, 5, 31, 1, GOLD)
    if key == "cinema":
        box(-16, 17, 32, 3, LIGHT)
        for x, lens in ((-13, RED), (1, "#279dcd")):
            box(x, 15, 13, 10, INK)
            box(x+1, 16, 11, 8, LIGHT)
            box(x+2, 17, 9, 6, lens)
            line([(x+4, 20), (x+6, 18)], LIGHT)
    if key == "artist":
        panel([(-16, 6), (-17, 0), (-10, -6), (8, -3), (14, 1), (11, 8)], RED)
        box(-8, -8, 3, 4, INK)
        line([(-14, 0), (-10, -3), (-5, -3)], "#ff8b83", 2)
        box(-13, 6, 26, 3, INK)
        line([(-10, 31), (8, 34), (11, 42)], INK, 5)
        line([(-10, 31), (8, 34), (11, 42)], RED, 3)
    if key == "doctor":
        line([(-6,30),(-7,36),(-4,38),(4,38),(8,35),(8,30)], "#257386", 2)
        disc(5,39,3,INK)
        disc(5,39,2,MINT)
        box(-10,32,5,2,RED)
        box(-8,31,2,5,RED)
    if key in ("cowboy", "beach", "detective", "sax"):
        crown = {"cowboy":"#a65237","beach":"#f5c75f","detective":"#ae7049","sax":"#45435e"}[key]
        panel([(-12,6),(-10,-4),(-6,-6),(1,-4),(8,-6),(11,-4),(13,6)],crown)
        box(-11,1,23,4, INK if key!="sax" else RED)
        box(4,2,4,3,GOLD)
        panel([(-20,3),(-10,6),(10,6),(20,3),(18,8),(8,10),(-12,10),(-18,8)],crown)
        box(-10,-2,3,3,"#ffcb87" if key!="sax" else "#827794")
        if key == "cowboy":
            panel([(-11,30),(11,30),(1,37)],RED)
            line([(-6,31),(1,34),(7,31)],LIGHT)
    if key in ("glasses", "sax", "detective"):
        for x in (-11,1):
            box(x,17,11,7,INK)
            box(x+2,18,7,5,"#343657")
            line([(x+2,21),(x+5,18)], "#90d4ff")
            box(x+6,19,1,2,LIGHT)
        box(-1,18,3,2,INK)
    if key == "pirate":
        panel([(-17,10),(-20,2),(-12,4),(-6,-5),(5,-5),(12,4),(19,2),(17,10)], SHADE)
        box(-14,8,29,2,GOLD)
        disc(0,1,4,LIGHT)
        box(-2,3,4,3,LIGHT)
        for x in (-2,1): box(x,0,2,2,INK)
        line([(-12,15),(13,24)],INK,2)
        disc(-5,20,5,INK)
    if key in ("wizard","night","santa"):
        cloth = {"wizard":"#723c9b","night":"#525796","santa":RED}[key]
        panel([(-16,8),(-10,-2),(3,-13),(16,-8),(18,0),(8,-4),(14,8)],cloth)
        box(-16,5,32,5,INK)
        box(-15,6,30,3,GOLD if key=="wizard" else LIGHT)
        disc(18,0,4,INK)
        disc(18,0,3,LIGHT)
        for x,y in [(-6,1),(2,-6),(5,2)]:
            box(x-1,y,3,1,GOLD)
            box(x,y-1,1,3,GOLD)
    if key == "chef":
        for color, radius in [(INK,8),(LIGHT,7)]:
            for x,y in [(-8,-1),(0,-5),(8,-1)]: disc(x,y,radius,color)
        box(-11,0,23,10,INK)
        box(-10,-3,21,11,LIGHT)
        box(-10,5,21,2,"#b8b6c2")
        for x in (-6,0,6): box(x,-3,1,5,"#b8b6c2")
    if key in ("helmet", "miner"):
        for color,r in [(INK,15),(GOLD,13)]:
            pygame.draw.circle(art,color,(39,28),r,draw_top_left=True,draw_top_right=True)
        box(-2,-5,5,13,OCHRE)
        box(-1,-4,2,11,LIGHT)
        box(-16,8,33,5,INK)
        box(-15,9,31,2,GOLD)
        if key == "miner":
            for r, color in ((6, INK), (5, SHADE), (4, LIGHT), (2, GOLD)):
                disc(5, 5, r, color)
            box(-10, 31, 3, 12, GOLD)
            box(8, 31, 3, 12, GOLD)
            box(-11, 38, 23, 3, OCHRE)
    if key == "space":
        for r,color in [(21,INK),(20,LIGHT),(18,"#6493bb")]:
            pygame.draw.circle(art,color,(39,34),r,2)
        line([(-14,12),(-11,7),(-8,6)], "#affaff", 2)
        box(-7,34,15,9,INK)
        box(-6,35,13,7,LIGHT)
        box(-4,37,5,3,RED)
        box(3,37,2,3,MINT)
    if key == "game":
        line([(-17,18),(-17,8),(-10,1),(9,1),(17,9),(17,20)],INK,5)
        line([(-17,18),(-17,8),(-10,1),(9,1),(17,9),(17,20)],MINT,2)
        for x in (-20,13):
            box(x,14,8,13,INK)
            box(x+1,16,6,9,"#3d436a")
            box(x+3,17,2,7,MINT)
        line([(18,25),(15,29),(7,29)],INK,2)
        box(4,27,6,4,SHADE)
        box(5,28,2,1,RED)
    if key == "sax":
        path = [(2,25),(8,25),(10,28),(6,42),(9,46),(15,46),(20,40),(20,35)]
        for width,color in ((7,INK),(5,OCHRE),(3,GOLD)):
            line(path,color,width)
        box(1,24,6,2,INK)
        panel([(18,40),(13,32),(26,29),(22,39)],GOLD)
        line([(14,32),(26,29)],INK,4)
        line([(15,31),(25,29)],"#ffe795",1)
        for i in range(4):
            disc(10-i,30+i*3,2,INK)
            box(9-i,29+i*3,2,2,LIGHT)
        for x,y in [(4,32+beat),(12,38-beat)]:
            box(x-3,y-2,7,6,INK)
            box(x-2,y-1,5,4,SKIN)
            box(x-1,y-1,3,1,LIGHT)
    return art


def silhouette(img):
    """Exact alpha bounds, including isolated pixels. Never keep the surface locked."""
    if not img.get_masks()[3]:
        return img.get_bounding_rect()
    try:
        alpha = pygame.surfarray.pixels_alpha(img)
    except (AttributeError, ImportError, NotImplementedError, ValueError, pygame.error):
        # pygame can be built without NumPy or with an incompatible channel layout.
        return img.get_bounding_rect()
    try:
        cols = alpha.any(axis=1).nonzero()[0]
        if not len(cols):
            return pygame.Rect(0, 0, 0, 0)
        rows = alpha.any(axis=0).nonzero()[0]
        return pygame.Rect(cols[0], rows[0], cols[-1]-cols[0]+1, rows[-1]-rows[0]+1)
    finally:
        del alpha


def draw_actor(surface, scene, x, y, *, outfit="auto", facing=1, angle=0, scale=1.,
               stride=0., nod=0, startled=False, alpha=255, clone=False, expression=None, squash=0., support=None):
    sprite = scene.portrait(startled=startled)
    if sprite is None:
        scene._draw_shapes(surface, int(x), int(y))
        return scene._pet_rect()
    if expression:
        sprite = scene.expressions.get(expression, sprite)
    k = scene.current_height() / 52
    # Composite at native pixel resolution, then transform the complete pose once.
    native = scene.sprite_source is not None and scene.sprite_source.get_size() == (38,52)
    if native:
        if not hasattr(scene, "_pose_sources"):
            scene._pose_sources = {}
        if sprite not in scene._pose_sources:
            scene._pose_sources[sprite] = pygame.transform.scale(sprite, (38,52))
        base = scene._pose_sources[sprite]
        img = pygame.Surface((78,72),pygame.SRCALPHA)
        stride = max(-1., min(1., stride))
        lift = round(abs(stride)*2)
        for sign in (-1,1):
            left = 0 if sign<0 else 19
            img.blit(base,(20+left+round(sign*stride*3),63-max(0,round(stride*sign*4))), (left,45,19,7))
        # Keep the waist connected without copying the moving feet twice.
        img.blit(base,(20,46-lift),(0,28,38,17))
        if lift:
            img.blit(base,(20,63-lift),(0,45-lift,38,lift))
        img.blit(base,(20+round(nod),18-lift),(0,0,38,30))
        if outfit != "auto":
            img.blit(gear(outfit, int(scene.anim*7)%2 if outfit=="sax" else 0),(0,-lift))
        visible = pygame.Rect(20,18,38,52)
        # Keep headroom for hats while rotating around the body, not the brim.
        img = img.subsurface((0,0,78,70))
    else:
        img = sprite
        k = 1.
        visible = img.get_rect()
    if facing < 0:
        img = pygame.transform.flip(img,True,False)
    ratio = max(.05,k*scale)
    if ratio != 1 or squash:
        img = pygame.transform.scale(img, (max(1,round(img.get_width()*ratio*(1+squash*.4))),
                                           max(1,round(img.get_height()*ratio*(1-squash)))))
    centre = (round(x), round(y) - (img.get_height()+1)//2)
    if angle:
        img = pygame.transform.rotate(img, round(angle))
    if alpha < 255:
        img = img.copy()
        img.set_alpha(max(0,int(alpha)))
    rect = img.get_rect(center=centre)
    if support is not None:
        # A tumbling actor pivots on the visible silhouette, including headgear.
        bounds = silhouette(img)
        rect.x = round(x)-bounds.centerx
        rect.y = max(-bounds.top, round(y)-bounds.bottom) if support=="floor" else round(y)-bounds.top
    surface.blit(img,rect)
    if not clone:
        if support is not None:
            hit = bounds.move(rect.topleft)
        elif not angle and not squash:
            hit = pygame.Rect(round(rect.x + visible.x*ratio),round(rect.y + visible.y*ratio),
                              round(visible.w*ratio),round(visible.h*ratio))
        else:
            hit = silhouette(img).move(rect.topleft)
        scene.stage_pose = outfit, scale, facing
        scene.stage_rect = hit if alpha > 25 else pygame.Rect(0,0,0,0)
        return hit
    return rect
