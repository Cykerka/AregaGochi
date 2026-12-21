"""Pygame control desk. The desktop owns installation and restart."""
import os
import sys
import random
import subprocess
import time
from functools import lru_cache
import pygame

from aregagochi import __version__, updates
from aregagochi.config import APP_TITLE, APP_VERSION


def _alive(pid) -> bool:
    """Процесс Арыга действительно жив? Статус в базе может быть старым."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if sys.platform == "win32":
        # Never send a console control signal to test a Windows PID.
        import ctypes
        from ctypes.wintypes import HANDLE
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = HANDLE
        handle = kernel.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE
        if not handle:
            return False
        try:
            return kernel.WaitForSingleObject(HANDLE(handle), 0) == 258
        finally:
            kernel.CloseHandle(HANDLE(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True

from aregagochi.core.catalog import EVENTS,CATEGORIES,RARITIES,WARDROBE
from aregagochi.core.conductor import open_store
from aregagochi.core.control import weights
from aregagochi.platform import autostart
from aregagochi.ui.text import load_font, wrap_text
from aregagochi.ui.chaos import icon

SIDEBAR = (17, 18, 30)
BG = (26, 28, 42)
CARD = (36, 39, 57)
HOT = (67, 73, 101)
SELECTED = (74, 59, 52)
ROSE = (255, 161, 164)
PANEL = (46, 50, 67)
FG = (247, 243, 232)
DIM = (176, 183, 202)
GOLD = (255, 202, 104)
MINT = (114, 222, 187)
SIZE = (1000, 668)
CLOTHES = {
    "auto":"По сценарию", "santa":"Дед Мороз", "beach":"Отпуск", "night":"Пижама",
    "glasses":"Очки", "tie":"Галстук", "cloak":"Плащ", "helmet":"Каска",
    "pirate":"Пират", "space":"Космонавт", "cowboy":"Ковбой", "wizard":"Чародей",
    "chef":"Повар", "doctor":"Доктор", "robe":"Халат",
    "tux":"Смокинг", "artist":"Художник", "cinema":"3D-очки", "miner":"Шахтёр",
}


@lru_cache(maxsize=32)
def fitting(key, scale=1):
    """Use the same pixel layers as the stage, without loading a save or a scene."""
    from aregagochi.ui.sprites import load_character
    from aregagochi.ui.actor import gear
    from aregagochi.config import ARYUG_DEFAULT_SPRITE
    image = pygame.Surface((78,72), pygame.SRCALPHA)
    if key == "auto":
        base = load_character(ARYUG_DEFAULT_SPRITE)
        if base:
            image.blit(pygame.transform.scale(base,(38,52)),(20,18))
    else:
        image.blit(fitting("auto"), (0,0))
        image.blit(gear(key,0), (0,0))
    if scale == 1:
        return image
    return pygame.transform.scale(image,(78*scale,72*scale))

PAGES = ("Главная", "Каталог", "Настройки", "Гардероб", "История", "Режиссёрская")
# Eight-pixel icons in the same order as the sidebar.
GLYPHS = (
    (0x18,0x3c,0x66,0xc3,0x42,0x5a,0x5a,0x7e),
    (0xff,0x81,0xff,0,0xff,0x81,0xff,0),
    (0x20,0xff,0x20,0x04,0xff,0x04,0x40,0xff),
    (0x66,0xdb,0x81,0xa5,0xe7,0x24,0x24,0x3c),
    (0x3c,0x42,0x91,0x91,0x89,0x81,0x42,0x3c),
    (0xff,0x99,0xff,0x81,0xbd,0x81,0x81,0xff),
)
LABELS = {
    "birthday":"День рождения Арыга (ДД.ММ)",
    "enabled":"Показывать Арыга", "frequency":"Интервал обычных визитов",
    "major":"Интервал больших постановок", "duration":"Длительность сцен",
    "intensity":"Общий интервал активности", "chaos":"Вес редких сцен",
    "dialogue":"Частота разговорных сценок", "clones":"Лимит клонов",
    "speed":"Скорость движения", "reading":"Время чтения",
    "profanity":"Разрешить ругань", "sound":"Звуковые эффекты",
    "volume":"Громкость", "night":"Ночной режим", "cursor":"Реакции на курсор",
    "monitor":"Реакции на диспетчер задач", "pranks":"Системные розыгрыши",
    "games":"Пауза в играх и полноэкранных окнах", "output":"Экран",
    "workspace":"Рабочие столы через запятую", "hidden":"Скрывать неоткрытые номера",
    "afk":"Замечать отсутствие хозяина", "idle_minutes":"Минут до проверки",
    "apps":"Реакции на приложения", "music":"Реакции на музыку",
    "cinema_titles":"Сайты по заголовку окна · YouTube, HDrezka и др.",
}
GROUPS = {
    "Общие": ("enabled", "autostart", "sound", "volume", "night", "afk", "idle_minutes", "output", "workspace"),
    "Реакции": ("apps", "cinema_titles", "music", "cursor", "monitor", "pranks", "profanity", "games"),
    "Постановки": ("frequency", "major", "intensity", "duration", "speed", "reading", "dialogue", "clones"),
    "Репертуар": ("chaos", "hidden", "rarity0", "rarity1", "rarity2", "rarity3", "rarity4", "birthday"),
}
TIPS = {
    "Общие": "Для авторежима оставьте экран и столы пустыми. Колесо мыши переключает группы.",
    "Реакции": "Распознавание HDrezka работает локально. Заголовки окон не сохраняются.",
    "Постановки": "Чем больше интервал, тем реже визиты. Множитель ×1 соответствует обычному темпу.",
    "Репертуар": "Чем больше вес, тем чаще выпадает сценка. День рождения используется в номере 179.",
}


@lru_cache(maxsize=1)
def stage_backdrop():
    """Бархатный занавес, софиты и сцена из пикселей под фигурку из гардероба."""
    s = pygame.Surface((145, 162), pygame.SRCALPHA)
    pygame.draw.rect(s, (48,46,78), s.get_rect(), border_top_left_radius=6, border_top_right_radius=6)
    for i in range(8):
        pygame.draw.rect(s, (48+i*3,46+i*2,78+i*4), (0,22+i*15,145,15))
    for x,y in [(39,34), (105,49), (35,96), (118,81), (79,38), (52,56), (93,106), (48,113)]:
        s.fill((247,220,162), (x,y-1,1,3))
        s.fill((247,220,162), (x-1,y,3,1))
    for left in (True, False):
        beam = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(beam,(255,207,143,35),((26,6),(35,6),(121,140),(53,140)))
        for x,w,c in [(0,15,(93,42,73)), (3,9,(145,58,84)), (9,7,(182,74,94)), (13,6,(118,45,74))]:
            pygame.draw.polygon(beam,c,((x,4),(x+w+13,4),(x+w-4,98),(x+w,141),(x,141)))
            pygame.draw.rect(beam,GOLD,(0,98,16,4))
        pygame.draw.polygon(beam,SIDEBAR,((18,7),(29,3),(40,15),(26,22)))
        pygame.draw.line(beam,GOLD,(27,22),(40,15),3)
        s.blit(beam if left else pygame.transform.flip(beam,True,False),(0,0))
    for x in range(16,136,14):
        s.fill((254,191,92),(x,2,2,2))
    s.fill((42,35,64), (0,140,145,22))
    pygame.draw.ellipse(s,(128,96,118),(17,132,111,23))
    pygame.draw.ellipse(s,(195,143,115),(18,132,109,20))
    pygame.draw.ellipse(s,(90,63,79),(41,138,63,9))
    for x in range(7,145,13):
        s.fill(GOLD,(x,157,3,2))
    return pygame.transform.scale(s, (290,324))


MODES = {"auto": "Авто", "on": "На публике", "quiet": "Тишина"}


STATES = {"отсутствует":"за кулисами", "отключён":"пауза", "quiet":"тишина", "away":"ждёт возвращения", "idle":"тихо ждёт",
          "fullscreen":"полный экран", "game":"игра", "normal":"вне рабочего пространства"}
ROLES = {"app":"Приложение", "cinema":"Кино", "minecraft":"Minecraft", "watch":"Наблюдатель", "tea":"Перерыв", "sax":"Саксофон", "mob":"Бунт клонов",
         "butter":"Масло", "helmet":"Лётчик-испытатель", "notice":"Объявление",
         "game":"Геймер", "check":"Проверка", "resolve":"Мотор!", "browser":"Браузер",
         "terminal":"Терминал", "editor":"Редактор", "cameo":"Импровизация"}


def role_name(key):
    return EVENTS[key].title if key in EVENTS else ROLES.get(key, key or "—")


def date(ts):
    return time.strftime("%d.%m %H:%M",time.localtime(ts)) if ts else "—"

class Hub:
    def __init__(self,store):
        self.store=store
        width,height = pygame.display.get_desktop_sizes()[0]
        initial = pygame.Rect((0,0), SIZE).fit((0,0,min(SIZE[0],max(1,width-32)),min(SIZE[1],max(1,height-70))))
        pygame.display.set_caption(f"{APP_TITLE} · Пульт театра")
        self.window = pygame.display.set_mode(initial.size, pygame.RESIZABLE)
        self.screen = pygame.Surface(SIZE)
        self.hover = (-1,-1)
        self.page=PAGES[0]
        self.font = load_font(22)
        self.small = load_font(19)
        self.title = load_font(36)
        self.heading = load_font(27)
        self.track = None
        self.group = next(iter(GROUPS))
        self.history = self.recent = ()
        self.dragging = False
        self.highlight = False
        self.hits=[]
        self.offset=0
        self.cat=self.rare=None
        self.sort=0
        self.query=self.input=self.buffer=""
        self.selected=None
        self.notice=""
        self.simulation=None
        self.workspace_log=[]
        self.tracking=False
        self.pending_launch=None
        self.update = updates.HubUpdate()
        self.install_requested = None
        self.refresh()

    def install_download(self):
        if self.update.busy or self.install_requested or not self.update.ready:
            return
        if not updates.installed():
            folder = updates.cache_file(self.update.ready).parent
            try:
                if sys.platform == "win32":
                    os.startfile(folder)
                else:
                    subprocess.Popen(["xdg-open", str(folder)])
            except OSError:
                self.notice = str(folder)
            return
        version = self.update.ready[0]
        self.install_requested = time.time()
        self.store.send("install_update", version)
        if not self.running():
            self.launch_pet()
        self.update.message = "Подготовка к установке и перезапуску…"

    def update_button(self):
        ready = self.update.ready if not self.update.busy and not self.install_requested else None
        if self.waiting or self.remote_download:
            label = "Установка отложена" if self.waiting else "Загрузка в фоне"
            self.button(426, 21, 246, label, lambda: None)
            return
        if self.install_requested:
            label = "Установка…"
        elif ready:
            label = (f"Установить {ready[0]}" if updates.installed()
                     else "Открыть папку")
        elif self.update.busy:
            label = self.update.message
        else:
            label = "Проверить обновления"
        # Bind the action that was actually drawn, even if the download
        # completes between painting and the next mouse event.
        self.button(426, 21, 246, label, self.install_download if ready else self.update.start,
                    primary=bool(ready))

    def refresh(self):
        self.status = self.store.get("status", {})
        if not isinstance(self.status, dict):
            self.status = {}
        active = self.running()
        self.waiting = active and self.status.get("update_waiting")
        self.remote_download = self.status.get("download") if active else None
        if self.install_requested and not self.waiting:
            if (self.store.get("update_failed", 0) >= self.install_requested
                    or time.time() - self.install_requested > 65):
                self.install_requested = None
                self.update.ready = None
                self.update.message = "Установка не началась. Проверьте обновления ещё раз."
        self.settings=self.store.settings()
        self.stats=self.store.stats()
        stamp=(self.status.get("output",""),self.status.get("workspace",""))
        if self.tracking and (not self.workspace_log or self.workspace_log[-1]!=stamp):
            self.workspace_log=(self.workspace_log+[stamp])[-4:]
        if self.simulation and self.simulation.done():
            result=self.simulation.result()
            self.notice=f'{result["days"]} дн. · {result["events"]} визитов · вне экрана {result["absent"]}% · повторов {result["repeats10"]}'
            self.simulation=None
        self.overrides=self.store.overrides()
        self.auto_enabled = autostart.is_autostart()
        if self.page == "Режиссёрская":
            self.recent = self.store.recent()
        if self.page == "История":
            self.history=self.store.db.execute("select *, 1 as complete from performances union all select *, 0 as complete from interruptions order by started desc limit 300").fetchall()

    def viewport(self):
        return self.screen.get_rect().fit(self.window.get_rect())

    def local(self, pos):
        rect = self.viewport()
        return ((pos[0]-rect.x)*SIZE[0]//max(1,rect.w),
                (pos[1]-rect.y)*SIZE[1]//max(1,rect.h))

    def present(self):
        rect = self.viewport()
        if rect.size != self.window.get_size():
            self.window.fill(BG)
        if rect.size == SIZE:
            self.window.blit(self.screen, rect)
        else:
            self.window.blit(pygame.transform.smoothscale(self.screen,rect.size),rect)
        pygame.display.flip()

    def label(self, x, y, text, color=FG, font=None, width=None, align="left"):
        font = font or self.font
        text = str(text)
        if width and font.size(text)[0] > width:
            text = text[:width]
            while text and font.size(text + "…")[0] > width:
                text = text[:-1]
            text += "…"
        surface = font.render(text, True, color)
        bounds = surface.get_rect()
        setattr(bounds, align, x)
        bounds.centery = y
        self.screen.blit(surface, bounds)

    def box(self, rect, color=CARD, radius=12, stroke=0):
        pygame.draw.rect(self.screen, color, rect, stroke, border_radius=radius)

    def button(self, x, y, w, text, fn, on=False, *, h=36, primary=False, left=False, quiet=False, danger=False):
        rect = pygame.Rect(x, y, w, h)
        hot = rect.collidepoint(self.hover)
        if primary:
            bg, fg = ((255, 223, 147) if hot else GOLD), SIDEBAR
        elif on:
            bg, fg = ((92, 71, 58) if hot else SELECTED), GOLD
        else:
            bg = HOT if hot else None if quiet else PANEL
            fg = ROSE if danger else FG if not quiet or hot else DIM
        if bg:
            self.box(rect, bg, 8)
        if on:
            self.box(rect, (126, 96, 61), 8, 1)
        self.label(x + 12 if left else rect.centerx, rect.centery, text, fg, width=w-18,
                   align="left" if left else "centerx")
        self.hits.append((rect, fn))

    def meter(self, x, y, w, value, color):
        self.box((x,y,w,6), PANEL, 3)
        if value:
            self.box((x,y,round(w*min(1,max(0,value))),6), color, 3)

    def download_bar(self, progress):
        size, total = progress
        text = f"Скачано {size / 1048576:.1f} МБ"
        if total:
            text += f" из {total / 1048576:.1f} МБ   ·   {min(100, size * 100 // total)}%"
            self.meter(210, 654, 764, size / total, MINT)
        else:
            self.meter(210, 654, 764, 0, MINT)
            offset = round(660 * abs(time.monotonic() % 2 - 1))
            self.box((210 + offset, 654, 104, 6), MINT, 3)
        self.label(210, 639, text, MINT, self.small)

    def scroll(self, x, y, h, count, shown):
        limit = max(0, count - shown)
        self.offset = max(0, min(self.offset, limit))
        if not limit:
            return
        thumb = max(26, h*shown//count)
        self.box((x, y, 5, h), PANEL, 2)
        self.box((x, y+round((h-thumb)*self.offset/limit), 5, thumb), DIM, 2)
        self.track = (pygame.Rect(x-5, y, 15, h), limit, thumb)

    def running(self):
        return time.time()-self.status.get("at",0)<15 and _alive(self.status.get("pid"))

    def send(self,action,value=None):
        running=self.running()
        if action=="toggle":
            self.pending_launch = None
            if running:
                self.store.send("shutdown")
                self.notice="Арыг выключается"
            else:
                self.launch_pet()
            return
        if action=="restart":
            if running:
                self.store.send("shutdown")
                self.notice="Перезапуск…"
                # Не спим в UI-потоке: новый процесс поднимется в main().
                self.pending_launch=time.monotonic()+1.5
                self.restart_deadline=self.pending_launch+10
            else:
                self.launch_pet()
            return
        check_blue = action == "scene" and value == "bsod"
        if action in ("scene", "random", "summon", "monitor", "boot") and (running or check_blue):
            if not self.settings["enabled"]:
                self.notice = "Возобновите показы на главной, чтобы позвать Арыга."
                return
            if self.settings["audience"] == "quiet":
                self.notice = "Смените режим «Тишина» на главной, чтобы позвать Арыга."
                return
            if action == "scene" and value in EVENTS and EVENTS[value].prank and not self.settings["pranks"]:
                self.notice = "Системные розыгрыши отключены в настройках реакций."
                return
        if check_blue and running and self.status.get("version") != APP_VERSION:
            # Older desktop processes render #001 inside a corner panel.
            from aregagochi.platform.autostart import launcher_argv, working_dir
            try:
                subprocess.Popen([*launcher_argv(), "--desktop", "--scene", "bsod"],
                                 cwd=working_dir(), start_new_session=True)
                self.notice = "Репетиция на весь экран. Перезапустите старую копию Арыга."
            except OSError:
                self.notice = "Не удалось открыть репетицию. Перезапустите Арыга."
            return
        self.store.send(action,value)
        if check_blue and not running:
            self.launch_pet()
            return
        self.notice = ("Команда отправлена" if running else "Арыг выключен. Команда останется в очереди на минуту.")

    def launch_pet(self,force=False):
        from aregagochi.platform.autostart import launcher_argv, working_dir
        if not force and self.running():
            self.notice="Арыг уже работает"
            return
        try:
            subprocess.Popen(launcher_argv(),cwd=working_dir(),stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError:
            self.notice = "Не удалось запустить Арыга. Проверьте установку."
            return
        self.notice="Арыг запускается"

    @property
    def notice(self):
        return self._notice

    @notice.setter
    def notice(self, message):
        self._notice = message
        self.notice_until = time.monotonic() + 5

    def change(self, key, value):
        if key == "autostart":
            self.store.put("autostart_configured", True)
            self.notice = ("Автозапуск обновлён" if autostart.set_autostart(value)
                           else "Не удалось изменить автозапуск")
            self.auto_enabled = autostart.is_autostart()
            return
        self.settings = self.store.settings()
        self.settings[key] = value
        self.store.put("settings", self.settings)
        self.notice = "Сохранено"

    def select_page(self, page):
        self.finish_edit(False)
        self.page, self.offset = page, 0
        self.notice = ""
        if page in ("История", "Режиссёрская"):
            self.refresh()

    def set_group(self, group):
        self.finish_edit(False)
        self.group = group
        self.notice = ""

    def adjust(self, key, delta):
        if key.startswith("rarity"):
            values = list(self.settings["rarity"])
            i = int(key[-1])
            values[i] = max(0, min(10000, values[i]+delta))
            self.change("rarity",values)
            return
        step, low, high = {"clones":(1,0,12), "volume":(.1,0,1),
                           "idle_minutes":(1,2,60)}.get(key, (.1,.2,5))
        self.change(key, min(high, max(low, round(self.settings[key]+step*delta,2))))

    def weight(self, key, value):
        self.overrides = self.store.overrides()
        self.overrides[key] = round(max(0,min(10,value)),2)
        self.store.put("weights", self.overrides)

    def edit(self, key, value):
        self.input, self.buffer = key, str(value)
        self.highlight = bool(self.buffer)
        pygame.key.start_text_input()

    def finish_edit(self, save):
        if not self.input:
            return
        key, text = self.input, self.buffer.strip()
        self.input = ""
        pygame.key.stop_text_input()
        if save:
            if key == "query":
                self.query = text
            else:
                if key == "workspace":
                    text = ",".join(v.strip() for v in text.split(",") if v.strip())
                elif key == "birthday":
                    from datetime import datetime
                    try:
                        text = datetime.strptime(text+".2000", "%d.%m.%Y").strftime("%m-%d")
                    except ValueError:
                        self.notice = "Укажите день и месяц, например 24.10"
                        return
                self.change(key, text)

    def cycle(self, key, items):
        value = getattr(self, key)
        setattr(self, key, items[(items.index(value)+1)%len(items)])
        self.offset = 0

    def reset_filters(self):
        self.finish_edit(False)
        self.cat = self.rare = None
        self.offset = self.sort = 0
        self.query = ""

    def draw(self):
        self.hits = []
        self.track = None
        self.screen.fill(BG)
        self.box((0, 0, 186, SIZE[1]), SIDEBAR, 0)
        self.screen.blit(fitting("auto"), (-2, -1))
        self.label(67, 34, APP_TITLE, GOLD, self.title)
        self.label(67, 57, "Пульт театра", DIM, self.small)
        for i, page in enumerate(PAGES):
            rect = pygame.Rect(10, 100 + 48*i, 166, 42)
            selected = self.page == page
            if selected or rect.collidepoint(self.hover):
                self.box(rect, SELECTED if selected else PANEL, 9)
            c = GOLD if selected else FG if rect.collidepoint(self.hover) else DIM
            for j, row in enumerate(GLYPHS[i]):
                for b in range(8):
                    if row & 128 >> b:
                        self.screen.fill(c, (22+b*2, rect.centery-8+j*2, 2, 2))
            self.label(48, rect.centery, page, c, width=125)
            self.hits.append((rect, lambda p=page: self.select_page(p)))

        active = self.running()
        self.label(210, 39, self.page, FG, self.title)
        c = MINT if active else DIM
        pygame.draw.circle(self.screen, c, (697, 39), 5)
        self.label(711, 39, "Запущен" if active else "Выключен", c)
        self.button(826, 21, 148, "Стоп-сцена", lambda: self.send("stop"), danger=True)
        self.update_button()
        self.label(16, 515, "Приложение", DIM, self.small)
        self.label(170, 515, __version__, MINT, self.small, align="right")
        self.button(14, 536, 158, "Перезапустить", lambda: self.send("restart"))
        self.button(14, 582, 158, "Выключить" if active else "Включить",
                    lambda: self.send("toggle"), primary=not active)
        self.label(93, 644, "Работает офлайн", DIM, self.small, align="centerx")
        page = (self.home, self.catalogue, self.options, self.wardrobe, self.log, self.studio)[PAGES.index(self.page)]
        hint = page()
        self.box((210, 624, 764, 1), PANEL)
        progress = self.remote_download or (self.update.busy and self.update.progress)
        if self.waiting:
            self.label(210, 645, "Обновление готово. Жду выхода из игры или полноэкранного режима.", MINT, self.small)
        elif progress:
            self.download_bar(progress)
        elif self.input:
            self.label(210, 645, "Enter    сохранить      Esc    отменить      Ctrl+A    выделить всё", GOLD)
        else:
            message = self.notice if time.monotonic() < self.notice_until or self.simulation else ""
            self.label(210, 645, message or self.update.message or hint,
                       GOLD if message else MINT if self.update.message else DIM, self.small, 760)

    def home(self):
        s = self.settings
        st = self.status if self.running() else {}
        state = st.get("state", "выключен")
        ready = st and s["enabled"] and s["audience"] != "quiet"
        outfit = s["costume"] if s["costume"] in WARDROBE else "auto"
        # Pixel-art backdrop. Keep the prop layers identical to the actor on stage.
        self.box((210, 80, 290, 526))
        self.screen.blit(stage_backdrop(), (210, 80))
        figure = fitting(outfit, 3)
        self.screen.blit(figure, figure.get_rect(midbottom=(355, 369)))
        self.label(355, 423, CLOTHES.get(outfit, outfit), FG, self.heading, 258, "centerx")
        self.button(230, 451, 250, "Сменить костюм", lambda: self.select_page("Гардероб"))
        self.label(355, 517, "Размер на экране", DIM, self.small, align="centerx")
        self.button(230, 539, 61, "−", lambda: self.send("scale", -1))
        self.label(355, 557, f'×{st["scale"]}' if st.get("scale") else "—", FG, self.heading, align="centerx")
        self.button(419, 539, 61, "+", lambda: self.send("scale", 1))

        self.box((518, 80, 456, 238))
        title = role_name(st["event"]) if st.get("event") else STATES.get(state, state).capitalize()
        self.label(540, 111, title, MINT if ready else DIM, self.heading, 405)
        next_visit = "—"
        if state == "отсутствует":
            remaining = max(0, int(st.get("next",0) - max(0, time.time()-st.get("at",0))))
            minutes, seconds = divmod(remaining, 60)
            next_visit = f"~ {minutes} мин {seconds:02} с"
        self.label(540, 152, "Последний визит", DIM)
        self.label(950, 152, date(st.get("last")), align="right")
        self.label(540, 185, "Следующий визит", DIM)
        self.label(950, 185, next_visit, align="right")
        self.box((540, 209, 410, 1), PANEL)
        hits = len(self.stats.keys() & EVENTS.keys())
        for x, label, value, ratio, tint in [
            (540, "Настроение", f'{st["mood"]}%' if "mood" in st else "—", st.get("mood", 0)/100, MINT),
            (753, "Открыто", f"{hits} / {len(EVENTS)}", hits/len(EVENTS), GOLD),
        ]:
            self.label(x, 237, label, DIM, self.small)
            self.label(x+195, 237, value, align="right")
            self.meter(x, 259, 195, ratio, tint)
        self.label(540, 294, f"Завершено выступлений   {sum(n for n,_ in self.stats.values())}", DIM, self.small)
        self.button(518, 335, 149, "Позвать", lambda: self.send("summon"), primary=True)
        self.button(677, 335, 143, "Прогнать", lambda: self.send("kick"))
        self.button(830, 335, 144, "Случайная", lambda: self.send("random"))
        self.button(518, 381, 222, "Пауза показов" if s["enabled"] else "Продолжить показы",
                    lambda: self.send("pause" if s["enabled"] else "resume"), not s["enabled"])
        self.button(750, 381, 224, "Уйти на полчаса", lambda: self.send("nap"))

        self.box((518, 434, 456, 172))
        self.label(540, 465, "Режим показов", FG, self.heading)
        if st.get("audience"):
            self.label(950, 465, "Есть зрители", MINT, self.small, align="right")
        for i, (key, title) in enumerate(MODES.items()):
            self.button(538+i*141, 492, 133, title, lambda k=key: self.change("audience", k), s["audience"] == key)
        hints = {
            "quiet": ("Арыг спрячется до смены режима.", "Настройки и история останутся доступны."),
            "on": ("Больше сценок для зрителей.", "В браузере Арыг воздержится от крепких шуток."),
            "auto": ("Во время захвата экрана в Hyprland Арыг", "играет чаще и выбирает деликатные шутки."),
        }
        for j, line in enumerate(hints[s["audience"]]):
            self.label(540, 553+j*22, line, DIM, self.small, 415)
        return "Ctrl+F    найти сценку          Ctrl+1–6    открыть раздел          Esc    остановить сценку"

    def filtered(self):
        query = (self.buffer if self.input=="query" else self.query).casefold().strip().replace("ё", "е")
        pool = [e for e in EVENTS.values()
                if (not self.cat or self.cat == e.category)
                and (not self.rare or self.rare == RARITIES[e.rarity])
                and (query in e.title.casefold().replace("ё","е") or query in (str(e.number), f"{e.number:03}"))]
        pool.sort(key=lambda e: (e.number, e.title, -self.stats.get(e.id,(0,0))[0])[self.sort])
        return pool

    def catalogue(self):
        self.field(210, 80, 250, "query", self.query, "Название или номер")
        self.button(469, 80, 193, self.cat or "Все категории", lambda: self.cycle("cat",[None,*CATEGORIES]), bool(self.cat))
        self.button(671, 80, 165, self.rare or "Все редкости", lambda: self.cycle("rare",[None,*RARITIES]), bool(self.rare))
        self.button(845, 80, 129, "Сбросить", self.reset_filters)
        self.button(210, 129, 169, ("По номеру","По названию","По частоте")[self.sort], lambda: self.cycle("sort",[0,1,2]))
        pool = self.filtered()
        self.label(540, 147, f"Найдено   {len(pool)}", DIM, self.small, align="right")
        self.scroll(547, 179, 425, len(pool), 12)
        shown = pool[self.offset:self.offset+12]
        if not any(e.id == self.selected for e in shown):
            self.selected = shown[0].id if shown else None
        if not pool:
            self.label(214, 221, "Подходящих сценок нет.", DIM)
            return "Уберите фильтр или измените запрос."
        for i, e in enumerate(shown):
            name = "Сюрприз" if self.settings["hidden"] and e.id not in self.stats else e.title
            self.button(210, 179+i*36, 327, f"{e.number:03}    {name}",
                        lambda k=e.id: setattr(self,"selected",k), self.selected == e.id, h=32, left=True, quiet=True)
        e = EVENTS[self.selected]
        n, last = self.stats.get(e.id,(0,0))
        val = self.overrides.get(e.id, 1.)
        hidden = self.settings["hidden"] and not n
        self.box((566, 129, 408, 477))
        self.label(587, 163, "Сюрприз" if hidden else e.title, GOLD, self.heading, 365)
        self.label(587, 198, e.category+" · "+RARITIES[e.rarity], DIM, self.small)
        if not hidden:
            self.screen.blit(icon(e.icon), (588, 232))
            for i, line in enumerate(wrap_text(self.font, e.line, 307)[:4]):
                self.label(644, 230+i*22, line, FG, width=307)
        else:
            self.label(587, 254, "Арыг ещё не играл эту сценку.", DIM)
        self.box((588, 319, 362, 1), PANEL)
        cooldown = max(0, int(last+e.cooldown-time.time()))
        values = [("Клоны", e.clones), ("Сыграно", n), ("Последний раз", date(last)),
                  ("До повтора", f"{cooldown} с" if cooldown else "—"),
                  ("Длительность", f"~ {self.duration(e.id)} с")]
        for i, (name, value) in enumerate(values):
            self.label(588, 342+i*27, name, DIM)
            self.label(950, 342+i*27, value, align="right")
        self.button(587, 481, 84, "− вес", lambda: self.weight(e.id, val-.25))
        self.label(710, 499, f"{val:g}", align="centerx")
        self.button(747, 481, 84, "+ вес", lambda: self.weight(e.id, val+.25))
        self.button(838, 481, 115, "Отключить" if val else "Включить", lambda: self.weight(e.id,0 if val else 1))
        self.button(587, 546, 183, "Репетиция", lambda: self.send("scene",e.id), primary=True)
        self.button(779, 546, 174, "Случайная", lambda: self.send("random",self.cat))
        return "Ctrl+F    найти          Стрелки    выбрать          Enter    репетиция          Случайная учитывает категорию"

    def field(self, x, y, w, key, value, hint):
        editing = key == self.input
        rect = pygame.Rect(x,y,w,36)
        self.box(rect, SIDEBAR, 8)
        self.box(rect, GOLD if editing else DIM if rect.collidepoint(self.hover) else PANEL, 8, 1)
        if editing:
            text = self.buffer
            while self.font.size(text)[0] > w-30:
                text = text[1:]
            end = x+12+self.font.size(text)[0]
            if self.highlight:
                self.box((x+10, y+5, end-x-7, 26), HOT, 3)
            self.label(x+12, y+18, text)
            self.box((end+2, y+8, 2, 20), GOLD)
        else:
            self.label(x+12, y+18, value or hint, FG if value else DIM, width=w-22)
        self.hits.append((rect, lambda: self.edit(key, value)))

    def options(self):
        for i, name in enumerate(GROUPS):
            self.button(210+i*193, 80, 184, name, lambda g=name: self.set_group(g), self.group == name)
        self.box((210, 133, 764, 469))
        for i, key in enumerate(GROUPS[self.group]):
            y = 149 + i*48
            if i:
                self.box((231, y-6, 720, 1), PANEL)
            if key.startswith("rarity"):
                index = int(key[-1])
                val = self.settings["rarity"][index]
                label = "Вес · " + RARITIES[index]
            elif key == "autostart":
                val = self.auto_enabled
                label = "Запускать при входе в систему"
            else:
                val = self.settings[key]
                label = LABELS[key]
            self.label(232, y+18, label, width=470)
            if isinstance(val, bool):
                rect = pygame.Rect(795, y, 156, 36)
                hot = rect.collidepoint(self.hover)
                self.label(875, y+18, "Вкл" if val else "Выкл", MINT if val else DIM, align="right")
                self.box((895, y+5, 56, 26), MINT if val else HOT if hot else PANEL, 13)
                pygame.draw.circle(self.screen, SIDEBAR if val else FG, (937 if val else 909, y+18), 9)
                if hot:
                    self.box((894, y+4, 58, 28), FG, 14, 1)
                self.hits.append((rect, lambda k=key,v=val: self.change(k, not v)))
            elif isinstance(val, str):
                if key == "birthday":
                    val = ".".join(reversed(val.split("-")))
                self.field(718, y, 233, key, val, "Авто")
            else:
                self.button(718, y, 56, "−", lambda k=key: self.adjust(k,-1))
                self.button(895, y, 56, "+", lambda k=key: self.adjust(k,1))
                caption = f"{val:g}" if key in ("clones","idle_minutes") or key.startswith("rarity") else (
                    f"{val:.0%}" if key=="volume" else f"×{val:g}")
                self.label(835, y+18, caption, align="centerx")
        return TIPS[self.group]

    def wardrobe(self):
        if len(WARDROBE) == 19:
            choices = [key for key in WARDROBE if key not in ("auto", self.settings["costume"])]
            self.button(826, 479, 148, "Случайный", lambda: self.change("costume", random.choice(choices)), h=125)
        for i, key in enumerate(WARDROBE):
            x, y = 210 + i%5*154, 80 + i//5*133
            rect = pygame.Rect(x, y, 148, 125)
            selected = self.settings["costume"] == key
            self.box(rect, SELECTED if selected else PANEL if rect.collidepoint(self.hover) else CARD)
            if selected:
                self.box(rect, GOLD, 12, 2)
                pygame.draw.circle(self.screen, GOLD, (x+128, y+20), 6)
            figure = fitting(key)
            self.screen.blit(figure, figure.get_rect(midbottom=(rect.centerx,y+83)))
            self.label(rect.centerx, y+103, CLOTHES.get(key,key), GOLD if selected else FG, width=140, align="centerx")
            self.hits.append((rect, lambda k=key: self.change("costume",k)))
        return "Выберите костюм для всех номеров. «По сценарию» вернёт автоматическую смену."

    def log(self):
        self.scroll(971, 132, 474, len(self.history), 14)
        for x, name in zip((223, 362, 646, 800, 873), ("Начало", "Сценка", "Костюм", "Время", "Итог")):
            self.label(x, 102, name, DIM, self.small)
        if not self.history:
            self.label(223, 161, "Здесь появятся сыгранные и прерванные сценки.", DIM)
        for i, row in enumerate(self.history[self.offset:self.offset+14]):
            y = 132+i*34
            if i%2 == 0:
                self.box((210, y, 750, 34), CARD, 6)
            self.label(223, y+17, date(row["started"]), DIM)
            self.label(362, y+17, role_name(row["event"]), width=275)
            self.label(646, y+17, CLOTHES.get(row["costume"],row["costume"]), DIM, width=145)
            self.label(800, y+17, f'{row["visible"]:.0f} с')
            self.label(873, y+17, "Финал" if row["complete"] else "Прервано", MINT if row["complete"] else ROSE, self.small)
        return "Последние 300 выступлений без репетиций. Листайте колёсиком или клавишами PgUp и PgDn."

    def show_dialogues(self):
        self.reset_filters()
        self.cat = "Живые диалоги"
        self.select_page("Каталог")

    def studio(self):
        self.label(210, 91, "Репетиции", GOLD, self.heading)
        self.button(403, 75, 220, "Проверить синий экран", lambda: self.send("scene", "bsod"))
        self.button(636, 75, 235, "Живые диалоги", self.show_dialogues)
        scenes = [("Кино", "cinema"), ("Resolve","resolve"), ("Браузер","browser"), ("Minecraft","minecraft"),
                  ("Анекдот","joke"), ("Саксофон","sax"), ("Бунт клонов","mob"), ("Подглядеть","watch"),
                  ("Каска","helmet"), ("Масло","butter"), ("Геймер","game"), ("Ты тут?","check"),
                  ("YouTube","youtube"), ("Roblox","roblox"), ("Клоны","188"), ("Зрители","159")]
        for i, (title,key) in enumerate(scenes):
            self.button(210+i%4*193, 118+i//4*43, 184, title, lambda k=key: self.send("scene",k))
        self.box((210, 303, 375, 299))
        self.label(229, 333, "На рабочем столе", FG, self.heading)
        for i, (key,name) in enumerate(zip(("workspace","output","queue","fps","cpu","ram"),
                                           ("Стол","Экран","Дальше","Кадры/с","ЦП, %","ОЗУ, МиБ"))):
            value = self.status.get(key)
            if key == "queue" and isinstance(value, list):
                value = next((v for v in value if v), "")
            self.label(229, 370+i*27, name, DIM)
            self.label(566, 370+i*27, value if value not in (None,"") else "—", width=227, align="right")
        self.label(229, 544, "Вес выбора · топ-5", GOLD, self.small)
        pool = weights(time.time(), time.localtime().tm_hour, self.stats, self.recent, self.settings, self.overrides)
        self.label(229, 571, "   ".join(f"{EVENTS[k].number:03} / {pool[k]:.1f}" for k in sorted(pool,key=pool.get,reverse=True)[:5]), DIM, self.small, 338)
        self.button(603, 303, 180, "Загрузка ОС", lambda: self.send("boot"))
        self.button(793, 303, 181, "btop / TaskMgr", lambda: self.send("monitor"))
        for i,(name,hour) in enumerate([("Ночь",2), ("День",14), ("По часам",None)]):
            self.button(603+i*126, 346, 119, name, lambda h=hour: self.send("clock",h))
        for i, factor in enumerate((1, 5, 20)):
            self.button(603+i*126, 389, 119, f"×{factor}", lambda f=factor: self.send("factor",f))
        self.button(603, 432, 157, "Запись столов", lambda: setattr(self,"tracking",not self.tracking), self.tracking)
        self.button(769, 432, 97, "− клон", lambda: self.adjust("clones",-1))
        self.button(877, 432, 97, "+ клон", lambda: self.adjust("clones",1))
        self.label(603, 491, " / ".join(ws or "?" for _,ws in self.workspace_log) if self.tracking else
                   f'Лимит клонов   {self.settings["clones"]}', DIM, width=366)
        self.label(603, 535, "Симуляция", GOLD, self.heading)
        for i, days in enumerate((1,7,30)):
            self.button(603+i*126, 565, 119, f"{days} сут.", lambda d=days: self.run_simulation(d))
        return "Репетиции не входят в историю. Вернуть обычную скорость можно кнопкой ×1."

    def run_simulation(self,days):
        if self.simulation:
            return
        from concurrent.futures import ThreadPoolExecutor
        from aregagochi.core.tour import simulate_tour
        pool=ThreadPoolExecutor(max_workers=1)
        self.simulation=pool.submit(simulate_tour,days,1,options=dict(self.settings),overrides=dict(self.overrides))
        pool.shutdown(wait=False)
        self.notice="Идёт симуляция…"

    def duration(self,key):
        from aregagochi.core.visits import Director
        if not hasattr(self,"clock"):
            self.clock=Director(random.Random(7))
        self.clock.settings=self.settings
        cache_key=(key,self.settings["duration"],self.settings["speed"],self.settings["reading"])
        if getattr(self,"last_duration_key",None)!=cache_key:
            self.clock.start(key,12)
            self.last_duration_key=cache_key
            self.last_duration=round(sum(t for _,t in self.clock.beats))
        return self.last_duration

    def drag_scroll(self, pos):
        if self.track:
            rect, limit, height = self.track
            self.offset = max(0, min(limit, round((pos[1]-rect.y-height/2)*limit/(rect.h-height))))

    def event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.local(event.pos)
            if self.dragging:
                self.drag_scroll(self.hover)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.dragging = False
        elif event.type == pygame.MOUSEWHEEL:
            if self.page == "Настройки" and not self.input and event.y:
                groups = list(GROUPS)
                self.set_group(groups[max(0,min(len(groups)-1, groups.index(self.group)-(1 if event.y>0 else -1)))])
            else:
                self.offset = max(0, self.offset-event.y*3)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.local(event.pos)
            if self.track and self.track[0].collidepoint(pos):
                self.dragging = True
                self.drag_scroll(pos)
                return
            self.finish_edit(self.input == "query")
            for rect, fn in self.hits:
                if rect.collidepoint(pos):
                    fn()
                    break
        elif self.input and event.type == pygame.TEXTINPUT:
            self.buffer = (("" if self.highlight else self.buffer) + event.text)[:128]
            self.highlight = False
            self.offset = 0
        elif event.type == pygame.KEYDOWN:
            self.key(event.key, getattr(event, "mod", 0))

    def key(self, key, mod):
        if self.input:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.finish_edit(key != pygame.K_ESCAPE)
            elif key == pygame.K_BACKSPACE or key == pygame.K_DELETE and self.highlight:
                self.buffer = "" if self.highlight else self.buffer[:-1]
                self.highlight = False
                self.offset = 0
            elif key == pygame.K_a and mod & pygame.KMOD_CTRL:
                self.highlight = True
            elif key in (pygame.K_END,pygame.K_RIGHT):
                self.highlight = False
            return
        if key == pygame.K_f and mod & pygame.KMOD_CTRL:
            self.select_page("Каталог")
            self.edit("query",self.query)
        elif mod & pygame.KMOD_CTRL and pygame.K_1 <= key <= pygame.K_6:
            self.select_page(PAGES[key-pygame.K_1])
        elif key == pygame.K_ESCAPE:
            self.send("stop")
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            step = 12 if self.page == "Каталог" else 14
            self.offset = max(0, self.offset + (step if key == pygame.K_PAGEDOWN else -step))
        elif self.page == "Каталог" and key in (pygame.K_UP, pygame.K_DOWN, pygame.K_RETURN, pygame.K_KP_ENTER):
            ids = [e.id for e in self.filtered()]
            if not ids:
                return
            index = ids.index(self.selected) if self.selected in ids else 0
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.send("scene", ids[index])
            else:
                index = min(len(ids)-1, max(0, index+(1 if key == pygame.K_DOWN else -1)))
                self.selected = ids[index]
                self.offset = min(index, max(self.offset, index-11))


def main():
    if sys.platform == "win32":
        # Reopening the tray command used to leave a full SDL process per click.
        import ctypes
        from ctypes.wintypes import HWND
        api = ctypes.windll.user32
        api.FindWindowW.restype = HWND
        previous = api.FindWindowW(None, f"{APP_TITLE} · Пульт театра")
        if previous:
            api.ShowWindow(HWND(previous), 9)
            api.SetForegroundWindow(HWND(previous))
            return
    pygame.display.init()
    pygame.font.init()
    started = time.time()
    hub=Hub(open_store())
    if (hub.store.get("intro_version") != APP_VERSION and not hub.running()
            and hub.settings["enabled"] and hub.settings["pranks"]
            and hub.settings["audience"] != "quiet" and hub.overrides.get("bsod", 1)):
        hub.launch_pet()
    clock=pygame.time.Clock()
    running=True
    refresh=0
    redraw=True
    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.MOUSEMOTION and not hub.dragging and not redraw:
                    # A static desk only changes when entering or leaving a control.
                    pos = hub.local(event.pos)
                    redraw = any(r.collidepoint(hub.hover) != r.collidepoint(pos) for r,_ in hub.hits)
                else:
                    redraw = True
                hub.event(event)
            if time.monotonic()>=refresh:
                if hub.store.get("update_exit", 0) > started:
                    break
                hub.refresh()
                refresh = time.monotonic() + (.35 if hub.update.busy or hub.remote_download or hub.install_requested else 2)
                redraw=True
            if hub.pending_launch is not None and time.monotonic()>=hub.pending_launch:
                if time.monotonic() >= hub.restart_deadline:
                    hub.pending_launch = None
                    hub.notice = "Не удалось дождаться выхода. Повтори перезапуск."
                elif hub.running():
                    hub.pending_launch=time.monotonic()+.3
                else:
                    hub.pending_launch=None
                    hub.store.drop("shutdown")
                    hub.launch_pet()
                    refresh=0
                redraw=True
            if redraw:
                hub.draw()
                hub.present()
                redraw=False
            clock.tick(24 if pygame.mouse.get_focused() else 8)
    finally:
        hub.store.db.close();pygame.quit()
