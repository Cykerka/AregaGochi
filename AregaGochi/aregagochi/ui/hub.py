"""Pygame control desk. Only typed mailbox commands leave this window."""
import os
import sys
import random
import subprocess
import time
from functools import lru_cache
import pygame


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
from aregagochi.core.control import DEFAULTS, weights
from aregagochi.platform import autostart
from aregagochi.ui.text import load_font
from aregagochi.ui.chaos import icon

BG = (26, 28, 39)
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

PAGES=("Главная","Каталог","Настройки","Гардероб","История","Режиссёрская")
LABELS={"enabled":"Персонаж включён","frequency":"Интервал визитов","major":"Интервал постановок","duration":"Длительность сцен","intensity":"Интервал активности","chaos":"Вес редких сцен","dialogue":"Частота разговорных событий","clones":"Лимит клонов","speed":"Скорость движения","reading":"Время чтения","profanity":"Разрешить ругань","sound":"Звуковые эффекты","volume":"Громкость","night":"Ночной режим","cursor":"Реакции на курсор","monitor":"Реакции на монитор","pranks":"Системные розыгрыши","games":"Пауза в полноэкранных окнах","output":"Выход (пусто = активный)","workspace":"Пространства через запятую","hidden":"Скрывать неоткрытые события"}
LABELS.update(afk="Отсутствие пользователя", idle_minutes="Минут до проверки",
              apps="Реакции на приложения", music="Реакции на музыку")
MODES = {"auto": "Авто", "on": "На публике", "quiet": "Тишина"}


STATES = {"quiet":"тишина", "away":"ждёт возвращения", "idle":"тихо ждёт",
          "fullscreen":"полный экран", "game":"игра", "normal":"вне рабочего пространства"}
ROLES = {"watch":"Наблюдатель", "tea":"Перерыв", "sax":"Саксофон", "mob":"Бунт клонов",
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
        self.window = pygame.display.set_mode(SIZE, pygame.RESIZABLE)
        self.screen = pygame.Surface(SIZE)
        self.hover = (-1,-1)
        pygame.display.set_caption("Арыг · Пульт театра")
        self.page=PAGES[0]
        self.font=load_font(16)
        self.title=load_font(26)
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
        self.refresh()

    def refresh(self):
        self.settings=self.store.settings()
        self.stats=self.store.stats()
        self.status=self.store.get("status",{})
        stamp=(self.status.get("output",""),self.status.get("workspace",""))
        if self.tracking and (not self.workspace_log or self.workspace_log[-1]!=stamp):
            self.workspace_log=(self.workspace_log+[stamp])[-4:]
        if self.simulation and self.simulation.done():
            result=self.simulation.result()
            self.notice=f'{result["days"]} дн. · {result["events"]} визитов · вне экрана {result["absent"]}% · повторов {result["repeats10"]}'
            self.simulation=None
        self.overrides=self.store.overrides()
        self.history=self.store.db.execute("select *, 1 as complete from performances union all select *, 0 as complete from interruptions order by started desc limit 300").fetchall()

    def viewport(self):
        return self.screen.get_rect().fit(self.window.get_rect())

    def local(self, pos):
        rect = self.viewport()
        return ((pos[0]-rect.x)*SIZE[0]//max(1,rect.w),
                (pos[1]-rect.y)*SIZE[1]//max(1,rect.h))

    def present(self):
        rect = self.viewport()
        if rect.size == SIZE:
            self.window.blit(self.screen, rect)
        else:
            self.window.fill(BG)
            self.window.blit(pygame.transform.smoothscale(self.screen,rect.size),rect)
        pygame.display.flip()

    def label(self,x,y,s,color=FG,font=None):
        self.screen.blit((font or self.font).render(str(s),True,color),(x,y))

    def button(self,x,y,w,s,fn,on=False):
        rect=pygame.Rect(x,y,w,32)
        hot = rect.collidepoint(self.hover)
        colour = (109,77,44) if hot and on else (85,63,46) if on else (63,69,92) if hot else PANEL
        pygame.draw.rect(self.screen,colour,rect,border_radius=6)
        if on:
            pygame.draw.rect(self.screen,GOLD,(x,y+6,3,20),border_radius=1)
        if self.font.size(s)[0] > w-18:
            while s and self.font.size(s+"…")[0] > w-18:
                s=s[:-1]
            s+="…"
        self.label(x+10,y+5,s,GOLD if on else FG)
        self.hits.append((rect,fn))

    def running(self):
        return time.time()-self.status.get("at",0)<15 and _alive(self.status.get("pid"))

    def send(self,action,value=None):
        running=self.running()
        if action=="toggle":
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
        self.store.send(action,value)
        self.notice="Команда отправлена"

    def launch_pet(self,force=False):
        from aregagochi.platform.autostart import launcher_argv, working_dir
        if not force and self.running():
            self.notice="Арыг уже работает"
            return
        subprocess.Popen(launcher_argv(),cwd=working_dir(),stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                         start_new_session=True)
        self.notice="Арыг запускается"
    def change(self,key,value):
        self.settings=self.store.settings()
        self.settings[key]=value
        self.store.put("settings",self.settings)
    def select_page(self,page):
        self.page,self.offset,self.input=page,0,""
    def weight(self,key,value):
        self.overrides=self.store.overrides()
        self.overrides[key]=round(max(0,min(10,value)),2)
        self.store.put("weights",self.overrides)
    def edit(self,key,value):
        self.input,self.buffer=key,str(value)
        pygame.key.start_text_input()
    def cycle(self,key,items):
        value=getattr(self,key)
        setattr(self,key,items[(items.index(value)+1)%len(items)])
        self.offset=0

    def draw(self):
        self.hits=[]
        self.screen.fill(BG)
        pygame.draw.rect(self.screen,(20,22,32),(0,0,182,SIZE[1]))
        pygame.draw.line(self.screen,PANEL,(190,50),(986,50))
        self.label(18,15,"Арыг",GOLD,self.title)
        self.label(18,609,"Пульт театра",DIM)
        pygame.draw.circle(self.screen,MINT,(23,644),4)
        self.label(36,634,"Локально",MINT)
        for i,page in enumerate(PAGES):
            self.button(12,72+41*i,160,page,lambda p=page:self.select_page(p),self.page==page)
        self.label(190,15,self.page,FG,self.title)
        s=self.settings
        if self.page=="Главная":
            status=self.status
            running = self.running()
            state = status.get("state", "выключен")
            pygame.draw.rect(self.screen, (35,38,52), (190,62,496,289), border_radius=12)
            pygame.draw.rect(self.screen, (35,38,52), (706,62,280,490), border_radius=12)
            self.label(728,84,"В гримёрке",GOLD,self.title)
            outfit = s["costume"]
            figure = fitting(outfit, 3)
            pygame.draw.ellipse(self.screen,(22,24,34),(766,351,160,20))
            self.screen.blit(figure,figure.get_rect(midbottom=(846,364)))
            name = CLOTHES.get(outfit,outfit)
            self.label(846-self.font.size(name)[0]//2,391,name,FG)
            self.button(728,434,236,"Сменить костюм",lambda:self.select_page("Гардероб"))
            self.button(728,476,236,"Выбрать сценку",lambda:self.select_page("Режиссёрская"))
            next_visit = "—"
            if running and state == "отсутствует":
                minutes, seconds = divmod(status.get("next",0),60)
                next_visit = f"~ {minutes} мин {seconds:02} с"

            rows=[("Состояние",STATES.get(state, state) if running else "выключен"),
                  ("Настроение",status.get("mood","—") if running else "—"),("На сцене",role_name(status.get("event")) if running else "—"),
                  ("Последний визит",date(status.get("last"))),("Следующий визит",next_visit),
                  ("Сыграно",sum(n for n,_ in self.stats.values())),("Открыто",f"{len(self.stats.keys() & EVENTS.keys())} / {len(EVENTS)}")]
            for i,(k,v) in enumerate(rows):
                self.label(206,74+i*40,k,DIM)
                self.label(415,74+i*40,v,MINT if i==0 and running else FG)
            pygame.draw.rect(self.screen,PANEL,(206,339,460,4))
            pygame.draw.rect(self.screen,GOLD,(206,339,round(460*len(self.stats.keys() & EVENTS.keys())/len(EVENTS)),4))
            for i,(title,action) in enumerate([("Позвать","summon"),("Прогнать","kick"),("Случайная сцена","random")]):
                self.button(190+i*166,382,156,title,lambda a=action:self.send(a))
            self.button(190,426,244,"Выключить Арыга" if running else "Включить Арыга",lambda:self.send("toggle"),running)
            self.button(442,426,244,"Перезапустить",lambda:self.send("restart"))
            paused=not s["enabled"]
            self.button(190,470,244,"Продолжить показы" if paused else "Пауза показов",
                        lambda:self.send("resume" if paused else "pause"),paused)
            self.button(442,470,244,"Уйти на полчаса",lambda:self.send("nap"))
            hint = {"quiet":"Без выходов, пока не сменишь режим.",
                    "on":"Больше сценок для зрителей.",
                    "auto":"При захвате экрана в Hyprland Арег выступает чаще."}
            public = running and status.get("audience")
            self.label(194,571, "Режим для зрителей активен" if public else hint[s["audience"]],
                       GOLD if public else DIM)
            for i, (key, title) in enumerate(MODES.items()):
                self.button(190+i*166, 520, 156, title, lambda k=key: self.change("audience", k),
                            s["audience"] == key)
        elif self.page=="Каталог":
            self.button(190,56,205,"Поиск: "+(self.query or "…"),lambda:self.edit("query",self.query))
            self.button(400,56,158,self.cat or "Все категории",lambda:self.cycle("cat",[None,*CATEGORIES]))
            self.button(565,56,140,self.rare or "Любая редкость",lambda:self.cycle("rare",[None,*RARITIES]))
            self.button(712,56,120,("По номеру","По названию","По частоте")[self.sort],lambda:self.cycle("sort",[0,1,2]))
            self.button(840,56,146,"Случайная",lambda:self.send("random",self.cat))
            pool=[e for e in EVENTS.values() if (not self.cat or self.cat==e.category) and (not self.rare or self.rare==RARITIES[e.rarity]) and (self.query.lower() in e.title.lower() or self.query==f"{e.number:03}")]
            pool.sort(key=lambda e:(e.number,e.title,-self.stats.get(e.id,(0,0))[0])[self.sort])
            count=max(1,(self.screen.get_height()-160)//38)
            self.offset=min(self.offset,max(0,len(pool)-count))
            for i,e in enumerate(pool[self.offset:self.offset+count]):
                name="Сюрприз" if s["hidden"] and e.id not in self.stats else e.title
                self.button(190,104+i*38,290,f"{e.number:03}   {name}",lambda k=e.id:setattr(self,"selected",k),self.selected==e.id)
            if not pool:
                self.label(196,124,"Ничего не найдено",DIM)
                self.selected = None
            elif not any(e.id == self.selected for e in pool):
                self.selected = pool[0].id
            if self.selected:
                e=EVENTS[self.selected]; n,last=self.stats.get(e.id,(0,0)); val=self.overrides.get(e.id,1.)
                hidden=s["hidden"] and not n
                self.label(496,110,"Сюрприз" if hidden else e.title,GOLD,self.title)
                self.label(496,155,e.category+" · "+RARITIES[e.rarity])
                if not hidden:
                    self.screen.blit(icon(e.icon),(495,181))
                    from aregagochi.ui.text import wrap_text
                    for i,line in enumerate(wrap_text(self.font,e.line,420)):
                        self.label(496,235+i*21,line)
                for i,line in enumerate([f"Клоны: {e.clones}    Сыграно: {n}",f"Последнее: {date(last)}",f"До восстановления: {max(0,int(last+e.cooldown-time.time()))} с",f"Вес: {val:g}   Длительность: ~{self.duration(e.id)} с"]):
                    self.label(496,328+i*28,line,DIM)
                self.button(496,460,142,"Репетиция",lambda:self.send("scene",e.id))
                self.button(643,460,100,"− вес",lambda:self.weight(e.id,val-.25))
                self.button(748,460,100,"+ вес",lambda:self.weight(e.id,val+.25))
                self.button(496,504,180,"Отключить" if val else "Включить",lambda:self.weight(e.id,0 if val else 1))
        elif self.page=="Настройки":
            keys=list(LABELS)+["rarity"+str(i) for i in range(5)]+["autostart"]
            self.offset=min(self.offset,max(0,len(keys)-15))
            for i,key in enumerate(keys[self.offset:]):
                y=61+i*37
                if y>self.screen.get_height()-80: break
                if key.startswith("rarity"):
                    j=int(key[-1]); val=s["rarity"][j]
                    self.label(190,y+5,"Вес: "+RARITIES[j])
                    self.button(576,y,62,"−",lambda i=j:self.rarity(i,-1))
                    self.label(654,y+5,val)
                    self.button(750,y,62,"+",lambda i=j:self.rarity(i,1))
                elif key=="autostart":
                    self.button(190,y,300,"Переключить автозапуск",autostart.toggle_autostart)
                else:
                    v=s[key];self.label(190,y+5,LABELS[key])
                    if key == "idle_minutes":
                        self.button(576,y,62,"−",lambda v=v:self.change("idle_minutes",max(2,v-1)))
                        self.label(654,y+5,v)
                        self.button(750,y,62,"+",lambda v=v:self.change("idle_minutes",min(60,v+1)))
                    elif isinstance(v,bool):
                        self.button(576,y,180,"Вкл" if v else "Выкл",lambda k=key,v=v:self.change(k,not v),v)
                    elif isinstance(v,str):
                        self.button(576,y,260,v or "Авто",lambda k=key,v=v:self.edit(k,v))
                    else:
                        step=1 if key=="clones" else .1
                        low=0 if key in ("volume","clones") else .2
                        high=1 if key=="volume" else 12 if key=="clones" else 5
                        self.button(576,y,62,"−",lambda k=key,v=v,step=step,low=low:self.change(k,max(low,round(v-step,2))))
                        self.label(654,y+5,v)
                        self.button(750,y,62,"+",lambda k=key,v=v,step=step,high=high:self.change(k,min(high,round(v+step,2))))
        elif self.page=="Гардероб":
            for i,key in enumerate(WARDROBE):
                x, y = 194+(i%4)*199, 65+(i//4)*137
                rect = pygame.Rect(x,y,188,125)
                selected = s["costume"] == key
                bg = (85,63,46) if selected else PANEL if rect.collidepoint(self.hover) else (35,38,52)
                pygame.draw.rect(self.screen,bg,rect,border_radius=10)
                figure = fitting(key)
                self.screen.blit(figure,figure.get_rect(midbottom=(rect.centerx,y+83)))
                text = CLOTHES.get(key,key)
                self.label(rect.centerx-self.font.size(text)[0]//2, y+91, text, GOLD if selected else FG)
                self.hits.append((rect,lambda k=key:self.change("costume",k)))
            self.label(195,612,"Для автоматической смены костюмов выбери «По сценарию».",DIM)
        elif self.page=="История":
            self.offset=min(self.offset,max(0,len(self.history)-16))
            if not self.history:
                self.label(196,83,"Здесь появятся сыгранные и прерванные сценки.",DIM)
            for i,row in enumerate(self.history[self.offset:self.offset+16]):
                self.label(190,70+i*32,f'{("✓" if row["complete"] else "×")}  {date(row["started"])}    {role_name(row["event"])}    {CLOTHES.get(row["costume"],row["costume"])}    {row["visible"]:.0f} с')
        else:
            for i,(label,action,val) in enumerate([("Загрузка ОС","boot",None),("btop / TaskMgr","monitor",None),("Стоп-сцена","stop",None),("Ночь","clock",2),("День","clock",14),("Местные часы","clock",None),("×1","factor",1),("×5","factor",5),("×20","factor",20),("Вспышка","scene","024"),("Клоны","scene","188")]):
                self.button(190+i%3*195,65+i//3*42,184,label,lambda a=action,v=val:self.send(a,v))
            self.button(785,65,195,"Столы: запись",lambda:setattr(self,"tracking",not self.tracking),self.tracking)
            self.button(785,107,195,"− клон",lambda:self.change("clones",max(0,s["clones"]-1)))
            self.button(785,149,195,"+ клон",lambda:self.change("clones",min(12,s["clones"]+1)))
            for i,(title,key) in enumerate([("Бунт клонов","mob"),("Подглядеть","watch"),
                                            ("Саксофон","sax"),("Мотор!","resolve"),("Масло","butter"),
                                            ("Геймер","game"),("Ты тут?","check"),("Вода","tea"),("Каска","helmet")]):
                self.button(585+i%3*130,252+i//3*42,125,title,lambda k=key:self.send("scene",k))
            for i,days in enumerate((1,7,30)):
                self.button(190+165*i,560,155,f"Симуляция {days} д.",lambda d=days:self.run_simulation(d))
            if self.tracking:
                self.label(785,210," → ".join(ws or "?" for _,ws in self.workspace_log))
            for i,(key,name) in enumerate(zip(("workspace","output","queue","fps","cpu","ram"),
                                              ("Стол","Экран","Дальше","Кадры/с","ЦП, %","ОЗУ, МиБ"))):
                value = str(self.status.get(key, "—"))
                if key == "queue":
                    value = value[:28] + ("…" if len(value)>28 else "")
                self.label(195,252+i*34,name,DIM)
                self.label(295,252+i*34,value if value not in ("None","[]","") else "—")
            self.label(190,475,"Вес выбора (пять наибольших)",GOLD)
            pool=weights(time.time(),time.localtime().tm_hour,self.stats,self.store.recent(),s,self.overrides)
            self.label(190,505,"  ".join(f"{EVENTS[k].number:03}: {pool[k]:.2f}" for k in sorted(pool,key=pool.get,reverse=True)[:5]))
        msg="Введите значение: "+self.buffer+"   [Enter]" if self.input else self.notice
        self.label(190,self.screen.get_height()-30,msg,GOLD)

    def run_simulation(self,days):
        if self.simulation:
            return
        from concurrent.futures import ThreadPoolExecutor
        from aregagochi.core.tour import simulate_tour
        pool=ThreadPoolExecutor(max_workers=1)
        self.simulation=pool.submit(simulate_tour,days,1,options=dict(self.settings),overrides=dict(self.overrides))
        pool.shutdown(wait=False)
        self.notice="Идёт симуляция…"

    def rarity(self,i,delta):
        values=list(self.settings["rarity"]);values[i]=max(0,values[i]+delta)
        self.change("rarity",values)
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

    def event(self,event):
        if event.type==pygame.MOUSEMOTION:
            self.hover = self.local(event.pos)
        elif event.type==pygame.MOUSEWHEEL:self.offset=max(0,self.offset-event.y*3)
        elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            for rect,fn in self.hits:
                if rect.collidepoint(self.local(event.pos)):fn();break
        elif self.input and event.type==pygame.TEXTINPUT:self.buffer+=event.text
        elif self.input and event.type==pygame.KEYDOWN:
            if event.key==pygame.K_BACKSPACE:self.buffer=self.buffer[:-1]
            if event.key in (pygame.K_RETURN,pygame.K_ESCAPE):
                if event.key==pygame.K_RETURN:
                    if self.input=="query":self.query=self.buffer;self.offset=0
                    else:self.change(self.input,self.buffer.strip())
                self.input="";pygame.key.stop_text_input()

def main():
    pygame.display.init()
    pygame.font.init()
    hub=Hub(open_store())
    clock=pygame.time.Clock()
    running=True
    refresh=0
    redraw=True
    try:
        while running:
            for event in pygame.event.get():
                redraw=True
                if event.type==pygame.QUIT:running=False
                else:hub.event(event)
            if time.monotonic()>=refresh:
                hub.refresh();refresh=time.monotonic()+2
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
