"""Score and clock shared by the desktop, previews and headless rehearsal."""
from collections import deque
from pathlib import Path
import random

from aregagochi import config
from aregagochi.core.mischief import Mischief
from aregagochi.core.catalog import EVENTS, COSTUMES
from aregagochi.core.control import DEFAULTS

PLAYS = {
    "strike": ("Клоны принесли на работу табуретки. Пахнет переговорами.", "Хор: восемь часов сна каждому процессу!", "Арыг: согласен. Но спите по очереди, мне страшно одному.", "Принято. Первым дежурит табурет."),
    "court": ("Суд рассматривает дело: {charge}.", "Свидетель: я всё видел. Правда, с закрытыми глазами.", "Судья: вещественное доказательство тоже просит закрыть глаза.", "Приговор: отпустить подсудимого. Улику уложить спать."),
    "revolt": ("Клоны открыли выборы нового Арыга.", "Кандидат номер два обещает отменить номер один.", "Урну перевернули. Внутри один голос и бутерброд.", "Победил бутерброд. У него хотя бы есть программа питания."),
    "parade": ("Парад принимает Арыг. Оркестр изображает один барабан.", "Левой! Другой левой! Чья это вообще левая?", "Последний ряд обогнал первый и потребовал медаль за скорость.", "Парад объявлен эстафетой. Барабан пришёл вторым."),
    "funeral": ("Арыг завещал похоронить себя в рабочее время.", "Коллеги принесли венок и недопитый чай.", "Минута молчания. Кто-то тихо размешивает сахар.", "Арыг: эй! Чашку оставьте. Я завещал только блюдце."),
    "heist": ("На столе лежит последний виртуальный бублик. Охрана удвоилась.", "Один клон отвлекает охрану дыркой от другого бублика.", "Подмена! Охрана бережно конвоирует пустое место.", "Арыг: верните дырку. Без неё у меня просто булка."),
}
RARE = {
    "gift": ("Я принёс подарок. Не тряси: там обещание.", "Упаковка стоила дороже обещания. Оставлю тебе обе."),
    "resign": ("Прошу уволить меня по собственному великолепию.", "Отказано. Подпись начальника совпадает с моей. Конфликт интересов."),
}
PERIODS = ("ночь", "раннее утро", "утро", "день", "вечер", "поздний вечер")
HELLO = ("Ты тоже пришёл проверить, спит ли компьютер?", "Я ещё сплю. Это пижама за меня вышла.",
         "Рабочий день открыт. Где тут кнопка закрыть?", "Добрый день. Приём граждан у нижнего края.",
         "Добрый вечер. Смена закончилась. Чья? Моя.", "Я уже в колпаке. У тебя какие оправдания?")
ACTS = {
    "check": [("Эй-эй, ты тут?",)],
    "game": [("Всё, не буду мешать.",)],
    "resolve": [("Ну чё, опять работать будешь? Сейчас камеру достану.", "Дубль первый. Бюджет закончился.")],
    "editor": [("Джан, я проверил твой код. На вкус как провод.",), ("Ошибку нашёл. Ты опять работаешь бесплатно.",)],
    "terminal": [("Я тоже так умею.", "sudo дай масла")],
    "browser": [("Ну чё, опять порнуху пошёл смотреть?", "Я отвернусь. Но ненадолго.")],
    "tabs": [("Ты зашёл на пять минут. Я засёк на календаре.",), ("Джан, у тебя вкладки размножаются или ты их разводишь?",)],
    "sax": [("", "Всё. Теперь это джаз.")],
    "watch": [()],
    "mob": [("Ребят, я же сказал, премию получит оригинал!", "", "Я вообще-то оригинал…")],
    "butter": [("Тут скользко. Я проверил.", "")],
    "notice": [("", "Я забыл.")],
    "tea": [("Джан, ты хоть воды попей.", "Я за компьютер переживаю. Он без тебя пропадёт.")],
}
NAMES = (*ACTS, "greeting", "joke", "monitor", "cameo", *PLAYS, *RARE, *Mischief.KINDS) + tuple(k for k in EVENTS if k.isdecimal())


def period(hour):
    return sum(hour >= boundary for boundary in (5, 8, 12, 17, 22))


def reading(text):
    return min(20., max(4., 2 + len(text) / 9))


class Director:
    def __init__(self, rng=None):
        self.settings = dict(DEFAULTS)
        self.selector = None
        self.rng = rng or random.Random()
        rows = (Path(config.PHRASES_FILE).parent / "jokes.txt").read_text(encoding="utf8").splitlines()
        self.jokes = [tuple(row.split("|")) for row in rows if row]
        self.history = deque(maxlen=6)
        self.deck = []
        self.kind = None
        self.next_small = (480 + 720*self.rng.betavariate(1, 5))
        self.next_big = (1800 + 3600*self.rng.betavariate(1, 5))
        self.sleep_until = self.now = 0.
        self.scale = 1.
        self.greeting = self.monitor = False
        self.monitor_open = False
        self.audience = False
        self.last_act = {}

    def observe_monitor(self, active):
        if active and not self.monitor_open:
            self.monitor = True
        if not active:
            self.monitor = False
        self.monitor_open = active

    def start(self, kind, hour):
        self.kind = kind
        self.period = period(hour) if self.settings["night"] else 3
        event = EVENTS.get(kind)
        self.costume = COSTUMES.get(event.number if event else 0, "night" if self.period in (0,1,5) else "auto")
        self.history.append(kind)
        if kind in ACTS:
            source = "tabs" if kind == "browser" and (self.audience or not self.settings["profanity"]) else kind
            choices = ACTS[source]
            self.script = self.rng.choice([v for v in choices if v != self.last_act.get(source)] or choices)
            self.last_act[source] = self.script
        elif kind == "joke":
            if not self.deck:
                self.deck = self.rng.sample(self.jokes, len(self.jokes))
            self.script = (*self.deck.pop(), "Микрофон выключите. Я сейчас сам засмеюсь.")
        elif kind in PLAYS:
            charge = self.rng.choice(("кража служебного бутерброда", "кража паузы между словами", "подделка собственной тени", "продажа воздуха в архиве"))
            self.script = tuple(line.format(charge=charge) for line in PLAYS[kind])
        elif event and kind.isdecimal():
            from aregagochi.core.dialogue import OPENING, EXTENDED
            self.script = EXTENDED.get(event.number, (OPENING.get(event.number,""),) +
                                       ("",)*max(0,len(event.actions)-2) + (event.line,))
        elif kind in RARE:
            self.script = RARE[kind]
        elif kind == "monitor":
            self.script = ("Я поднял белый флаг. Это официальная тряпка переговорщика.", "Память ест клон. Я только крошки подбираю.")
        elif kind == "greeting":
            self.script = (HELLO[self.period], "Ладно. Ключ под ковриком. Если что — я в компьютере.")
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
        if kind == "cameo":
            self.beats.append(("improv", 24 * duration))
        if kind == "watch":
            self.beats.append(("look", self.rng.uniform(4., 10.)))
        if kind in Mischief.KINDS:
            self.beats.append(("legacy", Mischief.DURATION[kind] * duration))
        if kind not in ACTS:
            self.beats.append(("bow", .95 * duration))
        self.beats.append(("exit", 1.2 / speed))
        # These two reactions must be brief even at extreme user settings.
        if kind in ("game", "check"):
            self.beats = [("enter", .55), ("line", 2.6 if kind == "game" else 4.), ("exit", .7)]
        self.index = 0
        self.elapsed = 0.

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
