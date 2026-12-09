"""Desktop encounter director. The scene acknowledges each beat by finishing its bubble."""
from collections import deque
import random


DIALOGUES = {
    "audit": ("Минутку. Я провожу аудит.", "Проверил клавиатуру. Буквы всё ещё вразнобой.", "Переделывать не буду. Это уже стиль."),
    "joke": ("Сейчас расскажу анекдот.", "Заходит процесс в бар. Бар завис.", "Ладно, в диспетчере задач смешнее было."),
    "meeting": ("Срочное собрание. Я уже здесь.", "Кворум есть. Я посчитал себя дважды.", "Протокол съел. Всем спасибо."),
    "science": ("Тише. Идёт эксперимент.", "Если долго смотреть на работу, её сделает кто-нибудь другой.", "Пока выборка маленькая. Продолжай."),
    "attention": ("Ты меня установил. Теперь это твоя проблема.",),
    "plan": ("У меня есть план. Правда, он ужасный.",),
    "rest": ("Я не бездельничаю. Я экономлю вычислительные ресурсы.",),
    "thought": ("Я тут подумал. Зря, конечно.",),
    "stare": ("Чё зыришь? Работать иди.",),
    "again": ("Опять ты со своей стрелкой. Она хоть привитая?",),
}
MODES = {"спокойный": 1.6, "обычный": 1., "назойливый": .75, "абсолютный хаос": .5}
INTERVALS = {"micro": (5, 15), "chat": (15, 40), "scene": (45, 120), "chaos": (150, 300)}


class BehaviorEngine:
    def __init__(self, mode="обычный"):
        self.mode = mode if isinstance(mode, str) and mode in MODES else "обычный"
        self.history = deque(maxlen=8)
        self.contacts = deque(maxlen=8)
        self.lines = deque()
        self.depart_after_dialogue = False
        self.clock = 0.
        self.boredom = self.attention = 0.
        self.curiosity = self.boldness = self.chaos = .5
        self.irritability = 0.
        self.due = {kind: self.delay(kind) for kind in INTERVALS}
        self.near = False

    def delay(self, kind):
        return random.uniform(*INTERVALS[kind]) * MODES[self.mode]

    def tick(self, dt, mood, near, touching, ready):
        self.clock += dt
        approached = near and not self.near
        self.near = near
        while self.contacts and self.clock - self.contacts[0] > 60:
            self.contacts.popleft()
        if approached:
            self.contacts.append(self.clock)
            self.attention *= .4
        self.irritability = min(1., len(self.contacts) / 4)
        self.boredom = min(1., self.boredom + dt / 90)
        self.attention = min(1., self.attention + dt / 60)
        if not ready:
            return
        if self.lines:
            return "speak", self.lines.popleft()
        if self.depart_after_dialogue:
            self.depart_after_dialogue = False
            return "depart", None
        if approached and self.clock > 3:
            if touching and random.random() < .3 + self.irritability / 3:
                return "flee", None
            kind = "again" if self.irritability > .4 else "stare"
        else:
            tier = next((k for k in reversed(INTERVALS) if self.clock >= self.due[k]), None)
            if tier is None:
                return
            self.due[tier] = self.clock + self.delay(tier)
            if tier == "micro":
                self.curiosity = random.random()
                return ("look" if self.curiosity > .35 else "hop"), None
            if tier == "chaos":
                self.chaos = random.random()
                return "chaos", None
            choices = [key for key, lines in DIALOGUES.items() if len(lines) > 1] if tier == "scene" else ["attention", "plan", "rest", "thought"]
            fresh = [k for k in choices if k not in list(self.history)[-3:]] or choices
            weights = {"attention": self.attention, "meeting": self.boldness, "science": self.curiosity,
                       "plan": self.chaos, "joke": self.boredom, "audit": self.irritability}
            kind = random.choices(fresh, [1 + 3 * weights.get(k, 0) for k in fresh])[0]
        self.boldness = min(1., max(0., mood / 100 + self.irritability / 3))
        self.history.append(kind)
        self.boredom *= .3
        self.depart_after_dialogue = len(DIALOGUES[kind]) > 1
        self.lines.extend(DIALOGUES[kind])
        return "speak", self.lines.popleft()
