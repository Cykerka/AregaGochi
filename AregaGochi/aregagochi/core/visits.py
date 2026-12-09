"""Score and clock shared by the desktop, previews and headless rehearsal."""
from collections import deque
from pathlib import Path
import random

from aregagochi import config
from aregagochi.core.mischief import Mischief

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
NAMES = ("greeting", "joke", "monitor", "cameo", *PLAYS, *RARE, *Mischief.KINDS)


def period(hour):
    return sum(hour >= boundary for boundary in (5, 8, 12, 17, 22))


def reading(text):
    return min(20., max(4., 2 + len(text) / 9))


class Director:
    def __init__(self, rng=None):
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

    def observe_monitor(self, active):
        if active and not self.monitor_open:
            self.monitor = True
        if not active:
            self.monitor = False
        self.monitor_open = active

    def start(self, kind, hour):
        self.kind = kind
        self.period = period(hour)
        self.history.append(kind)
        if kind == "joke":
            if not self.deck:
                self.deck = self.rng.sample(self.jokes, len(self.jokes))
            self.script = (*self.deck.pop(), "Микрофон выключите. Я сейчас сам засмеюсь.")
        elif kind in PLAYS:
            charge = self.rng.choice(("кража паузы между словами", "подделка собственной тени", "продажа воздуха в архиве"))
            self.script = tuple(line.format(charge=charge) for line in PLAYS[kind])
        elif kind in RARE:
            self.script = RARE[kind]
        elif kind == "monitor":
            self.script = ("Я поднял белый флаг. Это официальная тряпка переговорщика.", "Память ест клон. Я только крошки подбираю.")
        elif kind == "greeting":
            self.script = (HELLO[self.period], "Ладно. Ключ под ковриком. Если что — я в компьютере.")
        else:
            self.script = ()
        # Entrance, alternating speech and silent business, final bow, exit.
        self.beats = [("enter", 2.8 if self.period in (0, 1, 5) else 1.6)]
        for i, line in enumerate(self.script):
            self.beats.extend([("line", reading(line) + (9 if kind in PLAYS else 2)),
                               ("pause", 5.2 if kind in PLAYS else (5.8 if kind == "joke" else 2.5))])
        if kind == "cameo":
            self.beats.append(("improv", 48))
        if kind in Mischief.KINDS:
            self.beats.append(("legacy", Mischief.DURATION[kind]))
        self.beats.extend([("bow", 4.8 if kind == "joke" else 3.), ("exit", 2.)])
        self.index = 0
        self.elapsed = 0.

    def tick(self, dt, hour, hold=False, busy=False):
        self.now += dt
        if not self.kind:
            if self.now < self.sleep_until or (busy and not self.greeting and not self.monitor):
                return
            if self.greeting:
                self.greeting = False
                kind = "greeting"
            elif self.monitor:
                self.monitor = False
                kind = "monitor"
            elif self.now >= self.next_big:
                choices = [k for k in PLAYS if k not in list(self.history)[-4:]] or list(PLAYS)
                kind = self.rng.choice(choices)
                self.next_big = self.now + (1800 + 3600*self.rng.betavariate(1, 5)) * self.scale * (2 if hour < 5 else 1)
            elif self.now >= self.next_small:
                late = period(hour) in (0, 1, 5)
                kind = self.rng.choices(("joke", "cameo"), (1, 3) if late else (4, 1))[0]
                if kind == "cameo" and not late and self.rng.random() < .22:
                    kind = self.rng.choice(("twin", "note", "peek", "tantrum"))
                if self.rng.random() < .003 and not late:
                    rare = [item for item in RARE if item not in self.history]
                    if rare:
                        kind = self.rng.choice(rare)
                self.next_small = self.now + (480 + 720*self.rng.betavariate(1, 5)) * self.scale * (2.5 if late else 1)
            else:
                return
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
