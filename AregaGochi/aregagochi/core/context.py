"""Classified local signals. No window titles, keystrokes or media metadata."""
from dataclasses import dataclass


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


def classify(name):
    name = name.lower().removesuffix(".exe")
    for kind, tokens in (
        ("game", ("steam_app_", "gamescope", "minecraft", "robloxplayer", "dota2",
                  "cs2", "hl2_linux", "valorant", "league of legends", "eldenring",
                  "fortniteclient", "gta5", "cyberpunk2077", "win64-shipping")),
        ("resolve", ("davinciresolve", "davinci resolve", "resolve")),
        ("browser", ("firefox", "chromium", "chrome", "brave", "msedge", "vivaldi", "opera")),
        ("terminal", ("kitty", "alacritty", "windowsterminal", "konsole", "wezterm")),
        ("editor", ("code-oss", "vscode", "pycharm", "idea64", "jetbrains", "sublime_text")),
    ):
        if any(token in name for token in tokens):
            return kind
    return "editor" if name in ("code", "cursor") else ""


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

    def observe(self, sig, settings, now):
        before = self.mode
        was_public = self.audience
        self.audience = (settings["audience"] == "on" or
                         settings["audience"] == "auto" and sig.sharing)
        idle = (sig.idle or 0) if settings["afk"] else 0
        game = sig.app == "game" and settings["games"]
        if sig.locked or settings["audience"] == "quiet":
            self.mode = "quiet"
        elif sig.fullscreen and settings["games"]:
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
        if self.mode != "normal":
            self.pending = None
            self.candidate = ""
            if self.mode == "away" and before in ("idle", "normal"):
                return "check"
            if self.mode == "game" and before == "normal" and idle < 120 and old is not None:
                return self._once("game", now, 1800)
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
        if now < self.hold_until:
            return None
        if self.pending and (now >= self.next_remark or self.pending[0] == "159"):
            key, _ = self.pending
            self.pending = None
            return self._once(key, now, 600)
        if (settings["apps"] and self.candidate in ("browser", "resolve", "terminal", "editor")
                and 1.5 <= now - self.since <= 8 and now >= self.next_remark):
            return self._once(self.candidate, now, 3600 if sig.app == "browser" else 1800)
        return None

    def _once(self, key, now, delay):
        if now >= self.ready.get(key, 0):
            self.ready[key] = now + delay
            self.next_remark = now + (50 if self.audience else 150)
            return key
