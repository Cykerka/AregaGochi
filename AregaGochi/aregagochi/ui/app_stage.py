"""Local prop choreography for application reactions. No native child windows."""
from math import pi, sin

from aregagochi.ui import arcade, desktop_props, matinee
from aregagochi.ui.actor import draw_actor
from aregagochi.ui.props import Prop
from aregagochi.ui.stunts import ease


# The renderer is separate from the content registry so --check-content needs no SDL.
SCENES = {
    "premiere": (matinee.premiere, "tux"),
    "popcorn": (matinee.popcorn, "cinema"),
    "broadcast": (matinee.broadcast, "tie"),
    "vinyl": (matinee.vinyl, "game"),
    "mine": (arcade.mine, "miner"),
    "monster": (arcade.monster, "helmet"),
    "gamepad": (arcade.gamepad, "game"),
    "rocket": (arcade.rocket, "space"),
    "parcel": (arcade.parcel, "wizard"),
    "banner": (desktop_props.banner, "detective"),
    "tabs": (desktop_props.tabs, "glasses"),
    "console": (desktop_props.console, "glasses"),
    "chat": (desktop_props.chat, "game"),
    "files": (desktop_props.files, "tie"),
    "paint": (desktop_props.paint, "artist"),
}


def pose(name, t, u):
    """Lean in degrees, jump height in sprite pixels, and surprise."""
    if name == "premiere":
        return -16*sin(pi*ease(u, .3, .56)) + 11*ease(u, .76, .8), 0, u > .78
    if name == "mine":
        return 6*arcade.swing(u)-3, 0, .58 < u < .72
    if name == "monster":
        recoil = sin(pi*ease(u, .42, .78))
        return 16*recoil, 14*recoil, .3 < u < .82
    if name == "vinyl":
        return 9*sin(t*6), 3*abs(sin(t*6)), False
    if name == "gamepad":
        return 5*sin(t*8), 0, u > .75
    if name == "rocket":
        return 13*ease(u, .34, .7), 0, u > .47
    if name == "parcel":
        return 5*sin(10*t), 7*sin(pi*ease(u, .23, .53)), .25 < u < .55
    if name == "tabs":
        return 10*ease(u, .5, .75), 0, u > .6
    if name == "banner":
        return 8*sin(6*pi*u), 0, u > .7
    if name == "console":
        return -9*ease(u, .1, .44) + 16*ease(u, .48, .54), 0, u > .48
    if name == "broadcast":
        return -5+2*sin(t*9), 0, u > .75
    if name == "popcorn":
        return 3*sin(t*5), 0, (t*.88) % 1 > .85
    if name == "paint":
        return -3*sin(pi*u), 0, False
    return 4*sin(t*4), 0, False


def draw(dst, scene, player):
    d = player.director
    render, default = SCENES[d.animation]
    outfit = d.settings["costume"]
    side = player.side
    w, h = dst.get_size()
    size = min(scene.current_height(), w*.23, h*.35)
    phase = d.beats[d.index][0]
    moving = phase in ("enter", "exit")
    stride = sin(scene.anim*14) if moving else 0
    lean, jump, surprised = -3*stride, 0, False
    if not moving:
        # One continuous action over every line and pause, including short game visits.
        t = d.elapsed + sum(span for _, span in d.beats[1:d.index])
        duration = sum(span for _, span in d.beats[1:-1])
        u = min(1., t / duration)
        reveal = ease(min(t, duration-t), 0, min(.32, duration*.1))
        lean, jump, surprised = pose(d.animation, t, u)
        lean *= reveal
    hit = draw_actor(dst, scene, scene.x, scene.y - jump*size/52,
                     facing=-side if phase == "exit" else side,
                     angle=side*lean, scale=size / scene.current_height(),
                     outfit=default if outfit == "auto" else outfit,
                     stride=stride, nod=sin(scene.anim*3), support="floor",
                     startled=surprised)
    if not moving and reveal > .05:
        # All props retract *before* the actor begins walking out, on either edge.
        p = Prop(dst, scene.x, scene.y, side, size*reveal)
        render(p, t, u)
    return hit.centerx, min(hit.top, round(scene.y - size*1.52))
