"""Numbered repertoire. Aliases keep existing rehearsal commands stable."""
from dataclasses import dataclass
from aregagochi.core.choices import CHOICES
from aregagochi.core.content import catalogue

CATEGORIES = ("Система","Появления","Физическая комедия","Труппа","Реквизит","Профессии","Зрители","Распорядок","Легенды","Живые диалоги")
RARITIES = ("обычное","необычное","редкое","эпическое","легендарное")
RECOVERY = (600, 1800, 14400, 86400, 259200)
ALIASES = {1:"bsod",3:"update",20:"monitor",21:"peek",61:"strike",62:"court",63:"revolt",64:"parade",65:"funeral",66:"heist",103:"files",148:"joke",180:"greeting"}
CLONES = {5:1,8:1,19:1,23:1,25:1,27:1,39:1,55:1,91:1,105:1,109:3,114:1,122:1,125:2,128:2,133:1,140:3,173:3,181:1,182:1,183:4,184:4,186:1,187:1,188:4,189:4,190:4,192:3,193:4,194:4,195:1,196:3,198:1,199:5}
COSTUMES = {7:"glasses",10:"tie",29:"cloak",30:"glasses",38:"wizard",121:"pirate",122:"cowboy",123:"helmet",124:"wizard",125:"glasses",126:"doctor",127:"chef",128:"tie",130:"helmet",131:"glasses",136:"space",138:"cloak",140:"santa",176:"beach",161:"night",168:"night",170:"robe",171:"night",172:"night",173:"night",190:"cloak"}
WARDROBE = {"auto":"","santa":"🎁","beach":"🏝️","night":"🌙","glasses":"🕶️","tie":"👔","cloak":"🧥","helmet":"⛑️","pirate":"🏴‍☠️","space":"🧑‍🚀","cowboy":"🤠","wizard":"🎩","chef":"👨‍🍳","doctor":"🩺","robe":"🥋",
            "tux":"🎩","artist":"🎨","cinema":"🎞️","miner":"⛏️"}
PARENTS = {68:61,147:68,72:147,182:181,67:183,88:67,192:88,188:125,198:188}

@dataclass(frozen=True)
class Event:
    id: str
    number: int
    title: str
    icon: str
    actions: tuple
    line: str
    category: str
    rarity: int
    clones: int

    @property
    def prank(self):
        return self.number < 20 or self.id == "files"

    @property
    def cooldown(self):
        return RECOVERY[self.rarity]

EVENTS = {}
for n, (title, icon, cues, line) in enumerate(catalogue(), 1):
    category = sum(n > edge for edge in (20,40,60,90,120,140,160,180))
    rarity = (4 if n in (181,182,189,198,199,200) else 3 if n >= 181 else
              2 if n in (1,2,13,39,60,61,62,65,66,78,83,84,105,138,179) else int(n%3 == 0))
    key = ALIASES.get(n,f"{n:03}")
    EVENTS[key] = Event(key,n,title,icon,tuple(cues.split()),line,CATEGORIES[category],rarity,
                        CLONES.get(n,4 if 61 <= n <= 90 else 0))
for key, talk in CHOICES.items():
    EVENTS[key] = Event(key, int(key), talk.title, talk.icon, ("ask", "answer"),
                        talk.question, "Живые диалоги", 1, 0)
    COSTUMES[int(key)] = talk.outfit
# Акт «Бунт клонов» («mob») играется из Режиссёрской и фиксируется в истории,
# но не входил в репертуар каталога — добавим, чтобы его можно было найти и репетировать.
EVENTS["mob"] = Event("mob", 216, "Бунт клонов", "🧬", ("mob",),
                      "Ребят, я же сказал, премию получит оригинал!",
                      "Живые диалоги", 1, 0)
BY_NUMBER = {e.number:e for e in EVENTS.values()}
