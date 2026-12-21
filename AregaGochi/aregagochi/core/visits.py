"""Score and clock shared by the desktop, previews and headless rehearsal."""
from collections import deque
from pathlib import Path
import random

from aregagochi.core.mischief import Mischief
from aregagochi.core.catalog import EVENTS, COSTUMES
from aregagochi.core.choices import CHOICES
from aregagochi.core.control import DEFAULTS
from aregagochi.core.reactions import GAMES, LEGACY, OUTFITS, PROFILES, Repertoire

from aregagochi.core.content import ACT_NAMES, scripts, lines, jokes, pairs

PLAYS = scripts("plays", ("strike", "court", "revolt", "parade", "funeral", "heist"))
RARE = scripts("rare", ("gift", "resign"))
PERIODS = ("ночь", "раннее утро", "утро", "день", "вечер", "поздний вечер")
HELLO = lines("hello", ("Джан, добро пожаловать!",)*6, length=6)
ACTS = scripts("acts", ACT_NAMES, variants=True)
NAMES = (*ACTS, *(k for k in PROFILES if k not in ACTS), "intro", "bsod", "greeting", "joke", "monitor", "cameo", *PLAYS, *RARE, *Mischief.KINDS) + tuple(k for k in EVENTS if k.isdecimal())


def period(hour):
    return sum(hour >= boundary for boundary in (5, 8, 12, 17, 22))


def reading(text):
    return min(20., max(4., 2 + len(text) / 9))


class Director:
    def __init__(self, rng=None):
        self.settings = dict(DEFAULTS)
        self.selector = None
        self.rng = rng or random.Random()
        self.jokes = jokes()
        self.history = deque(maxlen=6)
        self.deck = []
        self.answer = None
        self.answer_boxes = ()
        self.kind = None
        self.next_small = (480 + 720*self.rng.betavariate(1, 5))
        self.next_big = (1800 + 3600*self.rng.betavariate(1, 5))
        self.sleep_until = self.now = 0.
        self.scale = 1.
        self.greeting = self.monitor = False
        self.monitor_open = False
        self.audience = False
        self.last_act = {}
        self.thanks_due = False
        self.dialogue_decks = {}
        self.repertoire = Repertoire(self.rng)
        self.animation = "legacy"
        self.reaction_app = ""
        self.reaction_phase = "open"
        self.callback = None

    def next_pair(self, key, choices):
        deck = self.dialogue_decks.setdefault(key, [])
        if not deck:
            deck.extend(dict.fromkeys(choices))
            self.rng.shuffle(deck)
            if len(deck)>1 and deck[-1] == self.last_act.get(key):
                deck[0], deck[-1] = deck[-1], deck[0]
        self.last_act[key] = deck.pop()
        return self.last_act[key]

    def observe_monitor(self, active):
        if active and not self.monitor_open:
            self.monitor = True
        if not active:
            self.monitor = False
        self.monitor_open = active

    def start(self, kind, hour, phase="open"):
        if kind == "bsod":
            kind = "intro"
        self.answer = None
        self.answer_boxes = ()
        self.animation = "legacy"
        self.reaction_app = kind if kind in PROFILES else ""
        self.reaction_phase = phase
        if self.reaction_app and kind not in LEGACY:
            kind = "game" if kind in GAMES else "app"
        if self.reaction_app and kind == "game" and phase == "close":
            kind = "app"
        callback, self.callback = self.callback, None
        # The intro shares the catalogue prank's cooldown and opt-out.
        self.kind = "bsod" if kind == "intro" else kind
        self.period = period(hour) if self.settings["night"] else 3
        event = EVENTS.get(kind)
        self.costume = COSTUMES.get(event.number if event else 0, "night" if self.period in (0,1,5) else "auto")
        self.history.append(self.kind)
        thanks = self.thanks_due and kind == "tea" and pairs("thanks")
        self.thanks_due = False
        if thanks:
            self.script = self.next_pair("thanks", thanks)
        elif self.reaction_app:
            self.animation, self.script = self.repertoire.draw(
                self.reaction_app, phase, ACTS, self.settings["profanity"] and not self.audience)
            self.costume = OUTFITS.get(self.animation, self.costume)
        elif kind in ACTS:
            source = "tabs" if kind == "browser" and (self.audience or not self.settings["profanity"]) else kind
            choices = ACTS[source]
            self.script = self.next_pair(source, choices)
        elif kind == "joke":
            if not self.deck:
                self.deck = self.rng.sample(self.jokes, len(self.jokes))
            self.script = self.deck.pop()
            if len(self.script) <= 3 and self.rng.random() < .38:
                self.script += (self.rng.choice(lines("outros", ("Всё.",))),)
        elif kind in PLAYS:
            charge = self.rng.choice(lines("charges", ("кража масла",)))
            self.script = tuple(line.replace("{charge}", charge) for line in PLAYS[kind])
        elif kind in CHOICES:
            talk = CHOICES[kind]
            self.script = (talk.question, talk.silence)
        elif event and kind.isdecimal():
            from aregagochi.core.dialogue import OPENING, EXTENDED
            self.script = EXTENDED.get(event.number, (OPENING.get(event.number,""),) +
                                       ("",)*max(0,len(event.actions)-2) + (event.line,))
            alternatives = pairs(kind)
            link = f"{callback}>{kind}"
            if callback and pairs(link) and event.number not in EXTENDED:
                self.script = self.next_pair(link, pairs(link))
            elif alternatives and len(self.script) == len(alternatives[0]):
                self.script = self.next_pair(kind, [self.script, *alternatives])
        elif kind in RARE:
            self.script = RARE[kind]
        elif kind == "monitor":
            self.script = lines("monitor", ("Сдаюсь!",))
        elif kind == "intro":
            self.animation = "intro"
            self.script = lines("intro", ("Ха-ха-ха, поверил?",), length=1)
        elif kind == "greeting":
            key = f"180.{self.period}"
            self.script = self.next_pair(key, [(HELLO[self.period], *lines("bye", ("Пока!",))), *pairs(key)])
        else:
            self.script = ()
        if kind=="191" and self.selector:
            self.script = self.script[1:] if getattr(self,"returning",False) else self.script[:1]
        # Silent beats have a physical duration, independent of reading speed.
        duration, speed = self.settings["duration"], self.settings["speed"]
        entry = 1.75 if self.period in (0, 1, 5) else 1.15
        self.beats = [("enter", entry / speed)]
        for i, line in enumerate(self.script):
            if line:
                base = reading(line)
                length = max(base, base * self.settings["reading"] * duration)
            else:
                length = {"mob": 6.8, "sax": 7., "notice": 3.2, "butter": 3.}.get(kind, 2.) * duration
            pause = 1.1 if kind == "joke" or kind in PLAYS else .55
            self.beats.extend([("line", length), ("pause", pause * duration)])
        if kind in CHOICES:
            self.beats[1] = ("line", max(12., self.beats[1][1]))
            self.beats[2] = ("pause", .22)
        if kind == "cameo":
            self.beats.append(("improv", 24 * duration))
        if kind == "watch":
            self.beats.append(("look", self.rng.uniform(4., 10.)))
        if kind in Mischief.KINDS:
            self.beats.append(("legacy", Mischief.DURATION[kind] * duration))
        if kind not in ACTS and kind != "app":
            self.beats.append(("bow", .95 * duration))
        self.beats.append(("exit", 1.2 / speed))
        if kind == "intro":
            self.beats.insert(0, ("blue_screen", Mischief.DURATION["bsod"]))
        # These two reactions must be brief even at extreme user settings.
        if kind in ("game", "check"):
            self.beats = [("enter", .55), ("line", 2.6 if kind == "game" else 4.), ("exit", .7)]
        self.index = 0
        self.elapsed = 0.

    def answer_at(self, pos):
        if self.kind not in CHOICES or self.index != 1 or self.answer is not None:
            return False
        talk = CHOICES[self.kind]
        for i, rect in enumerate(self.answer_boxes):
            if rect.collidepoint(pos):
                self.answer = i
                reply = (talk.left, talk.right)[i][1]
                self.script = (talk.question, reply)
                self.beats[3] = ("line", reading(reply)*max(1., self.settings["reading"]*self.settings["duration"]))
                self.elapsed = self.beats[1][1]
                self.answer_boxes = ()
                return True
        return False

    @property
    def blue_screen(self):
        return self.kind == "bsod" and self.beats[self.index][0] == "blue_screen"

    def tick(self, dt, hour, hold=False, busy=False):
        self.now += dt
        if not self.kind:
            if self.now < self.sleep_until or (busy and not self.greeting and not self.monitor):
                return
            large = self.now >= self.next_big
            system = self.greeting or self.monitor
            if self.greeting:
                self.greeting = False
                kind = "greeting"
            elif self.monitor:
                self.monitor = False
                kind = "monitor"
            elif self.now >= self.next_big:
                choices = [k for k in PLAYS if k not in list(self.history)[-4:]] or list(PLAYS)
                kind = self.rng.choice(choices)
                self.next_big = self.now + (1800 + 3600*self.rng.betavariate(1, 5)) * self.scale * self.settings["major"] * (2 if hour < 5 else 1)
            elif self.now >= self.next_small:
                late = period(hour) in (0, 1, 5)
                kind = self.rng.choices(("joke", "cameo"), (1, 3) if late else (4, 1))[0]
                if kind == "cameo" and not late and self.rng.random() < .22:
                    kind = self.rng.choice(("twin", "note", "peek", "tantrum"))
                if self.rng.random() < .003 and not late:
                    rare = [item for item in RARE if item not in self.history]
                    if rare:
                        kind = self.rng.choice(rare)
                self.next_small = self.now + (210 + 300*self.rng.betavariate(1, 5)) * self.scale * self.settings["frequency"] * (2.5 if late else 1)
            else:
                return
            if self.selector and not system:
                kind = self.selector(hour,large)
            if kind:
                self.start(kind, hour)
            return
        if hold:
            return
        self.elapsed += dt
        if self.elapsed >= self.beats[self.index][1]:
            self.index += 1
            self.elapsed = 0.
            if self.index == len(self.beats):
                self.kind = None

    def rest(self):
        self.next_small = max(self.next_small, self.now + (35 if self.audience else 75))
        self.next_big = max(self.next_big, self.now + (45 if self.audience else 90))

    def nap(self):
        self.kind = None
        self.sleep_until = self.now + 1800


def simulate(seed=1):
    director = Director(random.Random(seed))
    director.greeting = True
    visits = {}
    visible = 0
    for frame in range(86400 * 4):
        second = frame / 4
        was = director.kind
        director.tick(.25, int(second // 3600))
        visible += .25 if director.kind else 0.
        if director.kind and not was:
            visits[director.kind] = visits.get(director.kind, 0) + 1
    return {"seconds": 86400, "absent_percent": round(100 * (1-visible/86400), 2), "visits": visits}


def rehearse_events(events, hour):
    """Run synthetic platform signals through the production deduplication gates."""
    from tempfile import TemporaryDirectory
    from aregagochi.platform.life import first_boot_visit
    result = []
    with TemporaryDirectory() as directory:
        boot = 0
        folder = Path(directory)
        d = Director(random.Random(1))
        for event in events:
            if event == "boot":
                boot += 1
            if event in ("boot", "restart"):
                d = Director(random.Random(1))
                d.greeting = first_boot_visit(folder, str(boot))
            elif event in ("btop", "taskmgr", "close-monitor"):
                d.observe_monitor(event != "close-monitor")
            elif event not in ("unlock", "resume"):
                raise ValueError(event)
            d.tick(.1, hour)
            result.append((event, d.kind))
            # Complete this performance before the next injected signal.
            while d.kind:
                d.tick(d.beats[d.index][1], hour)
    return result
