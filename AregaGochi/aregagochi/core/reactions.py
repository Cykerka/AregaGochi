"""Offline application profiles. Never keep a process name, PID or title here."""
from collections import Counter
from dataclasses import dataclass
from fnmatch import fnmatchcase
import re

from aregagochi.core.content import ACT_NAMES, parse, read, valid_lines
from aregagochi.core.catalog import ALIASES
from aregagochi.core.mischief import Mischief

OUTFITS = {
    "premiere": "tux", "popcorn": "cinema", "broadcast": "tie", "vinyl": "game",
    "mine": "miner", "monster": "helmet", "gamepad": "game", "rocket": "space",
    "parcel": "wizard", "banner": "detective", "tabs": "glasses", "console": "glasses",
    "chat": "game", "files": "tie", "paint": "artist",
}
ANIMATIONS = frozenset(OUTFITS)
PHASES = ("open", "use", "close")
LEGACY = ("browser", "terminal", "editor", "resolve", "game")
RESERVED = (set(ACT_NAMES).difference(LEGACY) | set(ALIASES.values()) |
            set(Mischief.KINDS) | {"app", "cameo", "gift", "resign"})


@dataclass(frozen=True)
class Profile:
    aliases: tuple
    game: bool
    scripts: dict


def load_profiles(text, errors=None):
    if errors is None:
        errors = []
    profiles = {}
    patterns = set()
    for key, data in parse(text).items():
        if (not re.fullmatch("[a-z][a-z0-9_]{0,39}", key)
                or key in RESERVED
                or not isinstance(data, dict)):
            errors.append(f"reactions.json — неверный профиль {key}")
            continue
        aliases = data.get("match", [])
        game = data.get("game", False)
        if (not isinstance(aliases, list) or type(game) is not bool
                or key in LEGACY and game != (key == "game")
                or any(not isinstance(v, str) or not re.fullmatch(r"[a-z0-9_.* +:-]{1,80}", v)
                       or not v.strip("* ") or v in patterns for v in aliases)
                or len(aliases) != len(set(aliases))):
            errors.append(f"reactions.json — проверьте match и game в {key}")
            continue
        scripts = {}
        for phase in PHASES:
            rows = data.get(phase)
            options = []
            if isinstance(rows, list):
                for row in rows:
                    if (valid_lines(row) and 2 <= len(row) <= 3
                            and row[0] in ANIMATIONS and all(v.strip() for v in row[1:])
                            and (not game or phase == "close" or len(row) == 2)):
                        options.append(tuple(row))
            if not options or len({v[1:] for v in options}) != len(rows):
                errors.append(f"reactions.json — проверьте {key}.{phase}")
            scripts[phase] = tuple(dict.fromkeys(options))
        if all(scripts.values()):
            profiles[key] = Profile(tuple(aliases), game, scripts)
            patterns.update(aliases)
    for key in (*LEGACY, "other", "cinema"):
        if key not in profiles:
            errors.append(f"reactions.json — отсутствует {key}")
    return profiles


PROFILES = load_profiles(read("reactions.json"))
GAMES = frozenset(key for key, p in PROFILES.items() if p.game) | {"game"}
EXACT = {v: k for k, p in PROFILES.items() for v in p.aliases if "*" not in v}
PATTERNS = [(v, k) for k, p in PROFILES.items() for v in p.aliases if "*" in v]
# Broken custom data must not drop game protection or the original app families.
FALLBACK = {"game": ("steam_app_*", "gamescope", "*minecraft*", "*robloxplayer*",
                     "terraria", "terraria.bin.*", "tmodloader", "dota2", "dota 2", "cs2",
                     "cs2_linux64", "counter-strike 2", "sober", "org.vinegarhq.sober", "hl2_linux", "valorant*", "league of legends",
                     "eldenring", "fortniteclient*", "gta5", "cyberpunk2077", "*win64-shipping"),
            "resolve": ("resolve", "davinci resolve", "davinciresolve"),
            "browser": ("*firefox*", "chromium", "chrome", "brave*", "msedge", "vivaldi", "opera"),
            "terminal": ("terminal", "kitty", "alacritty", "windowsterminal", "konsole", "wezterm*"),
            "editor": ("code-oss", "vscode", "pycharm*", "idea64", "jetbrains*", "sublime_text",
                       "code", "cursor")}


def classify(name):
    name = name.strip().lower().removesuffix(".exe")
    if not name or name in ("aregagochi", "aryg", "quickshell", "xwayland", "progman", "workerw",
                            "shell_traywnd", "searchhost", "startmenuexperiencehost", "lockapp"):
        return ""
    if name in EXACT:
        return EXACT[name]
    for pattern, key in PATTERNS:
        if fnmatchcase(name, pattern):
            return key
    for key, patterns in FALLBACK.items():
        if (key == "game" or key not in PROFILES) and any(fnmatchcase(name, v) for v in patterns):
            return key
    return "other" if "other" in PROFILES else ""


class Repertoire:
    """Separate in-memory decks per app and phase. A public audience filters private lines."""
    def __init__(self, rng):
        self.rng = rng
        self.decks = {}
        self.last = {}
        self.animation = None
        self.opening = 0

    def draw(self, key, phase, acts, private):
        options = PROFILES[key].scripts[phase]
        slot = key, phase
        first = slot not in self.decks
        deck = self.decks.setdefault(slot, [])
        if not deck:
            deck.extend(options)
            if phase == "open" and key in LEGACY:
                source = "tabs" if key == "browser" else key
                deck.extend(("legacy", *v) for v in acts[source])
                if key == "browser":
                    deck.extend(("private", *v) for v in acts["browser"])
            self.rng.shuffle(deck)
        if not private:
            deck[:] = [v for v in deck if v[0] != "private"]
            if not deck:
                return self.draw(key, phase, acts, private)
        # Debut signature acts once. Later, exhaust the deck while alternating props.
        preferred = [v for v in deck if v[1:] != self.last.get(slot)] or deck
        def animation(row):
            return "legacy" if row[0] == "private" else row[0]

        fresh = [v for v in preferred if animation(v) != self.animation] or preferred
        # Play the most plentiful type first to avoid a tail of identical props.
        counts = Counter(map(animation, deck))
        pick = max(fresh, key=lambda v: counts[animation(v)])
        if first and phase == "open" and key in ("cinema", "resolve", "minecraft", "xmcl", "browser"):
            debuts = list(options)
            if key in ("cinema", "resolve"):
                debuts = [v for v in options if v[0] == "premiere"] or debuts
            if key == "browser" and private:
                debuts[1:1] = [("private", *v) for v in acts["browser"]]
            pick = debuts[self.opening % len(debuts)]
        deck.remove(pick)
        self.last[slot] = pick[1:]
        self.animation = animation(pick)
        return self.animation, pick[1:]
