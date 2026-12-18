"""Classified local signals. No window titles, keystrokes or media metadata."""
from dataclasses import dataclass

from aregagochi.core.reactions import PROFILES, GAMES, LEGACY, classify as classify


@dataclass(frozen=True)
class Signals:
    app: str = ""
    fullscreen: bool = False
    locked: bool = False
    idle: float | None = None
    music: bool = False
    sharing: bool = False
    output: str = ""
    workspace: str = ""
    closed: str = ""
    playing: bool = False

    @property
    def defer_install(self):
        return self.playing or self.app in GAMES or self.fullscreen or self.locked


class Attention:
    """One decision per sample, with hard silence above all entertainment."""
    def __init__(self):
        self.mode = "normal"
        self.audience = False
        self.last = None
        self.ready = {}
        self.next_remark = 0.
        self.hold_until = 0.
        self.candidate = ""
        self.since = 0.
        self.pending = None
        self.last_game = ""
        self.departure = None
        self.phase = "open"

    def observe(self, sig, settings, now):
        self.phase = "open"
        before = self.mode
        was_public = self.audience
        self.audience = (settings["audience"] == "on" or
                         settings["audience"] == "auto" and sig.sharing)
        idle = (sig.idle or 0) if settings["afk"] else 0
        game = sig.app in GAMES and settings["games"]
        if sig.locked or settings["audience"] == "quiet":
            self.mode = "quiet"
        elif game and sig.app != "game":
            self.mode = "game"
        elif (sig.fullscreen or sig.playing) and settings["games"]:
            self.mode = "fullscreen"
        elif game:
            self.mode = "game"
        elif idle >= settings["idle_minutes"] * 60:
            self.mode = "away"
        elif idle >= min(120, settings["idle_minutes"] * 30):
            self.mode = "idle"
        else:
            self.mode = "normal"
        old, self.last = self.last, sig
        if sig.closed == self.last_game:
            self.last_game = ""
        if self.mode != "normal":
            self.pending = None
            self.candidate = ""
            self.departure = None
            if self.mode == "away" and before in ("idle", "normal"):
                return "check"
            if (self.mode == "game" and before in ("normal", "fullscreen") and idle < 120
                    and old is not None and not old.playing and settings["apps"]):
                # A return after a long break gets a different farewell. Never
                # interrupt continuous play for a "use" line.
                if self.last_game == sig.app:
                    self.phase = "use"
                self.last_game = sig.app
                return self._once(sig.app, now, 900)
            return None
        if before != "normal":
            self.hold_until = now + (15 if before != "idle" else 3)
            self.candidate = sig.app
            self.since = now
        if self.audience and not was_public:
            self.pending = ("159", now + 40)
        if settings["music"] and sig.music and old and not old.music and not self.pending:
            self.pending = ("sax", now + 20)
        if sig.app != self.candidate:
            self.candidate, self.since = sig.app, now
        if self.pending:
            key, until = self.pending
            if now > until or (key == "sax" and not sig.music) or (key == "159" and not self.audience):
                self.pending = None
        if not settings["apps"]:
            self.departure = None
        elif sig.closed in PROFILES and sig.closed != sig.app and (not old or old.closed != sig.closed):
            self.departure = (sig.closed, now + 35)
        if now < self.hold_until:
            return None
        if self.pending and (now >= self.next_remark or self.pending[0] == "159"):
            key, _ = self.pending
            self.pending = None
            return self._once(key, now, 600)
        if not settings["apps"]:
            return None
        if self.departure:
            target, until = self.departure
            if now > until or sig.app == target:
                self.departure = None
            elif now >= self.next_remark:
                self.departure = None
                self.phase = "close"
                return self._once(target, now, 900)
        key = self.candidate
        if key in GAMES or key not in PROFILES and key not in LEGACY:
            return None
        dwell = now - self.since
        # Keep a debut available when a launcher was just in the foreground.
        debut = key in ("cinema", "resolve", "xmcl", "browser", "youtube", "obby", "twitch") and (key, "open") not in self.ready
        if 1.5 <= dwell <= 8 and (now >= self.next_remark or debut):
            return self._once(key, now, 1800 if key == "other" else 900)
        if key in PROFILES and 720 <= dwell <= 780 and now >= self.next_remark:
            self.phase = "use"
            return self._once(key, now, 1800)
        return None

    def _once(self, key, now, delay):
        slot = key, "game" if key in GAMES and self.phase != "close" else self.phase
        if now >= self.ready.get(slot, 0):
            self.ready[slot] = now + delay
            self.next_remark = now + (50 if self.audience else 150)
            return key
