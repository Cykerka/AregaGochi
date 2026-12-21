"""Interactive visits. Only the two painted buttons select a reply."""
import math
import pygame

from aregagochi.core.choices import CHOICES
from aregagochi.ui.actor import draw_actor, INK, GOLD, MINT, LIGHT
from aregagochi.ui.chaos import icon, stamp
from aregagochi.ui.text import load_font, wrap_text


def perform(surface, scene, d):
    talk = CHOICES[d.kind]
    phase = d.beats[d.index][0]
    t = d.elapsed
    side = scene.facing
    size = min(scene.current_height(), surface.get_width()*.25, surface.get_height()*.42)
    walk = math.sin(t*14) if phase in ("enter", "exit") else 0
    reaction = math.sin(math.pi*min(1., t/.76)) if d.index == 3 else 0.
    jump = reaction if d.answer == 0 else 0.
    tilt = reaction * (23 if d.answer == 1 else -9)
    outfit = d.costume if d.settings["costume"] == "auto" else d.settings["costume"]
    hit = draw_actor(surface, scene, scene.x, scene.y-size*.25*jump, support="floor",
                     scale=size/scene.current_height(), stride=walk, outfit=outfit,
                     facing=-side if phase == "exit" else side, angle=side*(tilt+walk*4),
                     nod=math.sin(scene.anim*4), startled=d.answer == 1 and reaction>.3)
    # The prop stays on the side opposite the answer panel.
    x, y = scene.x-side*.58*size, scene.y-.36*size
    motion = math.sin(scene.anim*3)
    turn = 0.
    zoom = 1.
    sign = (1, -1)[d.answer] if d.answer is not None else 0
    f = min(1., t/1.1) if d.index == 3 else 0.
    arc = math.sin(math.pi*f)
    if d.kind == "201":  # scales
        turn = 14*motion + sign*32*arc
    elif d.kind == "202":  # elevator
        y -= size*(.16*motion + (.55 if sign == 1 else -.21)*arc)
    elif d.kind == "203":
        x += side*size*.14*math.cos(scene.anim*3)
        y -= size*(.26+.24*motion)
        turn = 360*f*sign
    elif d.kind == "204":
        if .1 < f < .24:
            pygame.draw.circle(surface, LIGHT, (round(x), round(y-size*.2)), round(size*.29))
        zoom += .24*arc
    elif d.kind == "205":
        y -= size*.62*arc
        turn = sign*360*f
    elif d.kind == "206":
        turn = 35*motion
        for i, color in enumerate((MINT, GOLD, LIGHT)):
            start = round(x-.16*size), round(y+size*(.04+i*.05))
            pygame.draw.line(surface, color, start, (round(x+size*(.18+.1*motion)), start[1]), 3)
    elif d.kind == "207":
        turn = 180*f*sign
        if sign < 0:
            stamp(surface, icon(talk.icon), x, y-size*.31*arc, -turn, size/125)
    elif d.kind == "208":
        y += size*.11*motion
        turn = 19*math.sin(scene.anim*4)+sign*45*arc
    elif d.kind == "209":
        y -= size*.69*arc if sign > 0 else 0
        x -= side*size*.24*arc if sign < 0 else 0
        turn = 90*sign*arc
    elif d.kind == "210":
        zoom += .19*abs(math.sin(scene.anim*5))
    elif d.kind == "211":
        x += side*size*.12*motion
        y -= size*.18*abs(motion)
    elif d.kind == "212":
        turn = 12*abs(math.sin(scene.anim*6)) + sign*25*arc
    elif d.kind == "213":
        turn = 35*motion
        zoom += .3*arc
    elif d.kind == "214":
        turn = 360*f*sign
        zoom -= .65*arc
    elif d.kind == "215":
        y -= size*.4*arc
        turn = sign*720*f
    stamp(surface, icon(talk.icon), x, y, turn, size/125*zoom)
    return hit.midtop


def ask(surface, scene, d):
    talk = CHOICES[d.kind]
    width, height = surface.get_size()
    if not hasattr(scene, "choice_font"):
        scene.choice_font = load_font(17)
    font = scene.choice_font
    w = min(306, width-12)
    lines = wrap_text(font, talk.question, w-28)
    line = font.get_linesize()
    h = 102+line*len(lines)
    panel = pygame.Rect(0, 0, w, h)
    hit = scene.stage_rect or scene._pet_rect()
    panel.bottom = min(height-6, hit.bottom)
    if hit.centerx < width/2:
        panel.left = hit.right+12
    else:
        panel.right = hit.left-12
    panel.clamp_ip(surface.get_rect().inflate(-10, -10))
    if panel.colliderect(hit) and hit.top > h+10:
        panel.bottom = hit.top-5
    pygame.draw.rect(surface, INK, panel, border_radius=13)
    pygame.draw.rect(surface, LIGHT, panel, 2, border_radius=13)
    for i, text in enumerate(lines):
        surface.blit(font.render(text, True, LIGHT), (panel.x+14, panel.y+10+i*line))
    boxes = []
    pointer = scene._mouse_pos()
    for i, (label, _) in enumerate((talk.left, talk.right)):
        rect = pygame.Rect(panel.left+10, panel.bottom-84+i*38, w-20, 33)
        hover = rect.collidepoint(pointer)
        pygame.draw.rect(surface, LIGHT if hover else (MINT, GOLD)[i], rect, border_radius=7)
        text = font.render(label, True, INK)
        surface.blit(text, text.get_rect(center=rect.center))
        boxes.append(rect)
    remaining = max(0., 1-d.elapsed/d.beats[1][1])
    pygame.draw.rect(surface, MINT, (panel.left+13, panel.bottom-8, round((w-26)*remaining), 3))
    d.answer_boxes = tuple(boxes)
