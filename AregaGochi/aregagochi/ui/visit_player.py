"""Play director beats through the existing pet, input, bubble and native overlay."""
from datetime import datetime
import math

from aregagochi.core.behavior import MODES
from aregagochi.core.visits import Director
from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_FALL, STATE_PANIC, STATE_PAUSE, STATE_SULK
from aregagochi.ui.theatre import stage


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
        scene.director = self.director

    def update(self, dt, busy=False):
        s, d = self.scene, self.director
        if s.state == STATE_PANIC:
            s.invisible = False
            s.update(dt)
            return
        if s.menu_open:
            return
        if s.state in (STATE_DRAG, STATE_FALL, STATE_SULK) and d.kind:
            s.update(dt)
            return
        if s.pet.sleeping and not self.preview:
            # Preserve the old bed/menu interaction. A timed nap has its own menu row.
            s.invisible = False
            s.update(dt)
            return
        hour = datetime.now().hour if self.hour is None else self.hour
        d.scale = MODES[s.behavior.mode]
        previous = d.kind
        pointer = s._mouse_pos() if previous else None
        hold = bool(previous and s.bubble.visible and s.bubble.rect.collidepoint(pointer))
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
        if changed and phase == "enter":
            s.bubble.hide()
            s.behavior.lines.clear()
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
            self.home = int(width*(.23 if self.side == 1 else .77))
            s.facing = self.side
            # A quiet visit gradually restores even old saves stuck below angry.
            target = (55,48,64,75,60,52)[d.period]
            s.pet.mood += (target-s.pet.mood)*.25
        self.mark = (d.kind, d.index)
        if phase == "legacy":
            if changed:
                s.mischief.kind = d.kind
                if d.kind == "note":
                    s.mischief_stage.text = s.sass.on_event("mischief_note")
                else:
                    s.say("mischief_" + d.kind)
            s.mischief.elapsed = d.elapsed
            s.anim += dt
            s.bubble.update(dt)
            return
        if changed and s.mischief.kind:
            s.mischief.finish()
        if phase == "improv":
            s.vanish_timer = float("inf")
            s.update(dt)
            return
        s.anim += dt
        s.pet.update(dt)
        s.bubble.pointer = pointer
        s.bubble.update(dt)
        if phase == "line" and changed:
            s.bubble.show(d.script[(d.index-1)//2], duration)
        progress = min(1., d.elapsed/duration)
        offset = 1-progress if phase == "enter" else progress if phase == "exit" else 0.
        edge = -s.current_height() if self.side == 1 else s._screen_size()[0]+s.current_height()
        s.x = self.home + offset*(edge-self.home)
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
        if s.pet.sleeping or not d.kind or s.state == STATE_PANIC or d.beats[d.index][0] in ("improv","legacy"):
            s.draw(surface)
            return
        surface.fill((0,0,0))
        s._draw_pet(surface)
        stage(surface,s,d)
        s.bubble.draw(surface,s._bubble_anchor(),max_width=min(360,surface.get_width()-20))
        if s.menu_open:
            s._draw_menu(surface)
