"""Play director beats through the existing pet, input, bubble and native overlay."""
from datetime import datetime
import math

from aregagochi.core.behavior import MODES
from aregagochi.core.visits import ACTS, Director
from aregagochi.core.choices import CHOICES
from aregagochi.ui import acts, app_stage, choices
from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_FALL, STATE_PANIC, STATE_PAUSE, STATE_SULK
from aregagochi.ui.theatre import stage
from aregagochi.ui import (
    acrobats, audience, chaos, chores, company, disasters, daybook, encounters, ensemble, errands, gym, jobs, leisure, pageants, rides, roles, stagecraft, stunts,
)
from aregagochi.core.catalog import EVENTS


# Each bespoke renderer has the same signature. The rest keep the catalogue cues.
STAGED = {
    **dict.fromkeys(stunts.AIR, stunts.draw_air),
    25: stunts.draw_door,
    27: stunts.draw_portal,
    **dict.fromkeys(acrobats.NUMBERS, acrobats.draw),
    **dict.fromkeys(range(45,49), rides.draw),
    **dict.fromkeys(range(54,58), gym.draw),
    **dict.fromkeys(range(58,61), disasters.draw),
    **dict.fromkeys(range(67,78), ensemble.office),
    **dict.fromkeys(range(78,84), company.draw),
    **dict.fromkeys(range(84,91), pageants.draw),
    **dict.fromkeys(range(91,97), leisure.draw),
    **dict.fromkeys(range(97,103), chores.draw),
    **dict.fromkeys(range(104,113), stagecraft.draw),
    **dict.fromkeys(range(113,121), errands.draw),
    **dict.fromkeys(range(121,131), jobs.draw),
    **dict.fromkeys(range(131,141), roles.draw),
    **dict.fromkeys(range(141,148), encounters.draw),
    **dict.fromkeys(range(149,159), encounters.draw),
    159: audience.draw,
    **dict.fromkeys(range(160,180), daybook.draw),
}


STAGED_ALIASES = {"joke": encounters.draw, "greeting": daybook.draw}


class VisitPlayer:
    def __init__(self, scene, hour=None):
        self.scene = scene
        self.director = Director()
        self.hour = hour
        self.mark = None
        self.preview = False
        self.finished = False
        self.home = 0
        self.side = 1
        self.glance = 0.
        self.shy = False
        self.placed = False
        self.pointer_seen = False
        self.approaches = 0
        self.dodge = 0.
        scene.director = self.director

    def low_motion(self):
        """A pause between captions can still contain a fall or a punchline."""
        d = self.director
        if d.blue_screen:
            return True
        if not d.kind or self.scene.state != STATE_PAUSE or d.animation in app_stage.SCENES:
            return False
        phase = d.beats[d.index][0]
        if phase == "pause":
            return not (d.kind.isdecimal() and int(d.kind) in STAGED)
        return phase == "look" or (phase == "line" and d.kind in (
            "joke","greeting","monitor","tea","browser","tabs","editor"
        ))

    def update(self, dt, busy=False):
        s, d = self.scene, self.director
        s.resolve_tap()
        if s.state == STATE_PANIC:
            s.invisible = False
            s.update(dt)
            return
        # Сильный бросок: Арыг реально ушёл за край и отсутствует. Сцену не
        # двигаем и не возвращаем его на середину, пока таймер не истечёт.
        if s.throw_absence > 0:
            s.update(dt)
            if s.throw_absence > 0:
                return
        if s.returned_from_throw:
            s.returned_from_throw = False
            if d.kind and s.throw_streak >= 3 and d.kind not in ("check", "game"):
                s.throw_streak = 0
                d.start("helmet", self.hour if self.hour is not None else datetime.now().hour)
                self.mark = None
            elif d.kind:
                # Выступление не телепортирует его назад: начинаем выход
                # заново с той же сцены — вход с края, реплики, финал.
                # Returning from a throw must never replay the fullscreen prank.
                if d.kind in CHOICES:
                    # A throw before answering restarts the question. After
                    # answering, resume the selected punchline.
                    d.index = 3 if d.answer is not None else 0
                else:
                    d.index = 1 if d.animation == "intro" else 0
                d.elapsed = 0.0
                self.mark = None
        if s.menu_open:
            return
        if (s.storming or s.leaving_after_slap) and d.kind:
            s.update(dt)
            return
        if s.state in (STATE_DRAG, STATE_FALL, STATE_SULK) and d.kind:
            s.update(dt)
            return
        if s.pet.sleeping and not self.preview:
            # Preserve the old bed/menu interaction. A timed nap has its own menu row.
            s.invisible = False
            s.update(dt)
            return
        # Игрок перенёс Арыга вручную: сцена продолжается там, где его
        # положили. Раньше директор каждый кадр возвращал его в home —
        # отсюда и телепорт на точку спавна.
        if s.manual_placed and d.kind:
            width, _ = s._screen_size()
            self.home = int(max(35, min(width - 35, s.x)))
            self.placed = True
            s.manual_placed = False
        hour = datetime.now().hour if self.hour is None else self.hour
        d.scale = MODES[s.behavior.mode]*d.settings["intensity"]*(.38 if d.audience else 1.)
        previous = d.kind
        pointer = s._mouse_pos() if previous else None
        if (previous and previous.isdecimal() and 141 <= int(previous) <= 147
                and d.beats[d.index][0] in ("line", "pause") and d.settings["cursor"]):
            # Hit the last visible pose, including a runner far from the starting mark.
            hit = s.stage_rect if s.stage_rect is not None else s._pet_rect()
            inside = pointer[0] >= 0 and hit.inflate(40, 40).collidepoint(pointer)
            if inside and not self.pointer_seen:
                self.approaches += 1
                turn = previous == "144" and self.approaches >= 2
                if turn or previous in ("141", "143", "146", "147"):
                    if not s.bubble.visible and (not d.script[0] or d.index >= 3):
                        s.bubble.show(d.script[-1])
                    if turn:
                        s.facing *= -1
                    if previous in ("143", "146"):
                        width = s._screen_size()[0]
                        margin = max(35, min(.14*width, s.current_height()*.6))
                        step = 90 if pointer[0] < hit.centerx else -90
                        target = max(margin, min(width-margin, self.home+step))
                        self.dodge += self.home-target
                        self.home = target
            self.pointer_seen = inside
        hold = bool(previous not in ("game", "check") and previous and s.bubble.visible and s.bubble.rect.collidepoint(pointer))
        d.tick(dt, hour, hold, busy)
        if not d.kind:
            if previous or self.mark:
                self.finished = self.preview
                self.mark = None
                s.bubble.hide()
                s.mischief.finish()
            s.invisible = True
            return
        s.invisible = False
        phase, duration = d.beats[d.index]
        changed = self.mark != (d.kind, d.index)
        if phase == "blue_screen":
            s.bubble.hide()
            return
        if changed and phase == "exit":
            # The reading minimum may outlast a short game/AFK beat.
            s.bubble.hide()
        if changed and phase == "enter":
            if d.settings["sound"] and d.kind not in ("watch", "check", "game"):
                from aregagochi.ui.stage_audio import cue
                cue(d.settings["volume"])
            self.placed = False
            s.stage_pose = None
            s.bursts.clear()
            self.dodge = 0.
            self.approaches=0
            self.pointer_seen=False
            s.bubble.hide()
            s.behavior.lines.clear()
            s.particles.clear()
            s.mischief.finish()
            s.vanishing = False
            s.first_appearance = False
            s.pet.sleeping = False
            s.state = STATE_PAUSE
            s.spin = s.hop_height = 0.
            s.ignored_for = 0.
            s.neglect_announced = s.neglect
            self.side = d.rng.choice([-1, 1])
            width, _ = s._screen_size()
            fraction = .32 if d.kind=="mob" and width<900 else .23
            self.home = int(width*(fraction if self.side == 1 else 1-fraction))
            s.facing = self.side
            self.glance = 0.
            if d.kind == "watch":
                self.shy = d.rng.random()<.5
            # A quiet visit gradually restores even old saves stuck below angry.
            target = (55,48,64,75,60,52)[d.period]
            s.pet.mood += (target-s.pet.mood)*.25
        if d.kind == "watch" and pointer and d.settings["cursor"]:
            mx,my=pointer
            width,height=s._screen_size()
            near = mx>=0 and abs(my-height*.58)<s.current_height() and (
                mx if self.side>0 else width-mx)<s.current_height()*.95
            self.glance += (float(near)-self.glance)*(1-math.exp(-dt*(9 if near else 2)))
        else:
            self.glance = 0.
        self.mark = (d.kind, d.index)
        if phase == "legacy":
            if changed:
                s.mischief.kind = d.kind
                if d.kind == "note":
                    s.mischief_stage.text = s.sass.on_event("mischief_note")
                else:
                    if d.kind in EVENTS:
                        s.bubble.show(EVENTS[d.kind].line)
                    else:
                        s.say("mischief_" + d.kind)
            s.mischief.elapsed = d.elapsed
            s.anim += dt
            s.bubble.update(dt)
            return
        if changed and s.mischief.kind:
            s.mischief.finish()
        if phase == "improv":
            s.vanish_timer = s.mischief.remaining = 3600.
            s.update(dt)
            return
        s.anim += dt
        if s.particles or s.bursts:
            s._update_particles(dt)
        s.sass.update(dt)
        s.pet.update(dt)
        s.bubble.pointer = pointer
        s.bubble.update(dt)
        if phase == "line" and changed:
            line = d.script[(d.index-1)//2]
            if line and not (d.kind in CHOICES and d.index == 1):
                s.bubble.show(line, duration)
        progress = min(1., d.elapsed/duration)
        progress = progress*progress*(3-2*progress)
        offset = 1-progress if phase == "enter" else progress if phase == "exit" else 0.
        edge = -s.current_height() if self.side == 1 else s._screen_size()[0]+s.current_height()
        self.dodge *= math.exp(-dt*12)
        s.x = self.home + offset*(edge-self.home) + self.dodge*(1-offset)
        s.y = s.floor_y()
        s.spin = 0.
        if phase == "line" and d.period in (0, 1, 5):
            s.spin = 3*math.sin(s.anim*1.4)
        if d.kind == "funeral" and 0 < d.index < 7:
            s.spin = 80
        if phase == "bow":
            s.spin = self.side*14*math.sin(math.pi*progress)
        if d.kind == "parade" and phase == "line":
            s.y -= abs(math.sin(s.anim*6))*5

    def draw(self, surface):
        s, d = self.scene, self.director
        d.answer_boxes = ()
        s.stage_rect = None
        s.other_half = None
        if s.invisible:
            # Арыг улетел/ушёл: на экране не должно остаться ни его, ни
            # декораций сцены. Иначе замороженный кадр висит до возвращения.
            surface.fill((0, 0, 0))
            return
        if s.state in (STATE_DRAG, STATE_FALL, STATE_SULK) or s.storming:
            s.draw(surface)
            return
        if not self.placed:
            s.stage_pose = None
        if d.blue_screen and s.state != STATE_PANIC:
            s.mischief_stage.draw_intro(surface, d.elapsed / d.beats[d.index][1])
            return
        if s.pet.sleeping or not d.kind or s.state == STATE_PANIC or d.beats[d.index][0] in ("improv","legacy"):
            if d.kind == s.mischief.kind == "files":
                # Reserve the other half for the four animated paper labels.
                from aregagochi.ui.actor import draw_actor
                surface.fill((0, 0, 0))
                w, h = surface.get_size()
                height = min(s.current_height(), h*.45, w*.32)
                hit = draw_actor(surface, s, s.x, s.y, facing=s.facing, support="floor",
                                 scale=height/s.current_height(), nod=math.sin(s.anim*4))
                s.bubble.draw(surface, hit.midtop, max_width=min(360, w//2 - 26))
                s.mischief_stage.draw_props(surface, s)
                if s.menu_open:
                    s._draw_menu(surface)
            elif d.kind == "glitch" and s.mischief.kind==d.kind:
                import pygame
                surface.fill((0,0,0))
                w,h=surface.get_size()
                panel=pygame.Rect(8,max(0,h-min(270,h)-8),min(460,w-8),min(270,h))
                s.mischief_stage.draw_props(surface.subsurface(panel),s)
                s.mischief_stage.dismiss_rect.move_ip(panel.topleft)
            else:
                s.draw(surface)
            return
        surface.fill((0,0,0))
        anchor=s._bubble_anchor()
        if self.placed:
            s._draw_pet(surface)
        elif d.kind in CHOICES:
            anchor = choices.perform(surface, s, d)
        elif d.animation == "intro":
            from aregagochi.ui.actor import draw_actor
            phase = d.beats[d.index][0]
            stride = math.sin(d.elapsed * 15) if phase in ("enter", "exit") else 0.
            # Three short chuckles, then let the punchline sit still.
            laugh = math.sin(math.pi * min(3., d.elapsed * 4)) ** 2 if phase == "line" else 0.
            hit = draw_actor(surface, s, s.x, s.y, facing=s.facing, stride=stride,
                             angle=s.spin + s.facing * (stride * 3 + laugh * 7),
                             squash=laugh * .08, expression="blink" if laugh > .6 else None,
                             support="floor")
            anchor = hit.midtop
        elif d.animation in app_stage.SCENES:
            anchor = app_stage.draw(surface, s, self)
        elif d.kind in ACTS:
            anchor = acts.draw(surface, s, self)
        elif d.kind in STAGED_ALIASES:
            anchor = STAGED_ALIASES[d.kind](surface, s, d, EVENTS[d.kind].number, self.home)
        elif d.kind.isdecimal() and d.kind in EVENTS:
            number = EVENTS[d.kind].number
            performance = STAGED.get(number)
            if performance:
                anchor = performance(surface, s, d, number, self.home)
            else:
                anchor = chaos.draw(surface,s,d,EVENTS[d.kind],d.settings)
        else:
            s._draw_pet(surface)
            stage(surface,s,d)
            if d.settings["costume"] != "auto":
                chaos.costume(surface,d.settings["costume"],s.x,s.y,s.current_height())
                s.stage_pose = d.settings["costume"], 1., s.facing
        if s.particles and d.beats[d.index][0] not in ("improv","legacy"):
            s._draw_particles(surface)
        below = d.kind == "052" and not self.placed and d.index == 1
        if below and s.stage_rect is not None:
            anchor = s.stage_rect.midbottom
        s.bubble.draw(surface,anchor,max_width=min(360,surface.get_width()-20),below=below)
        s._draw_bursts(surface)
        if d.kind in CHOICES and d.index == 1 and not s.menu_open:
            choices.ask(surface, s, d)
        if s.menu_open:
            s._draw_menu(surface)
