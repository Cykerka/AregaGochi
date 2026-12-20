"""The running pet is the only consumer of the local control mailbox."""
import os
import time
from pathlib import Path
from aregagochi import config
from aregagochi.core.catalog import EVENTS
from aregagochi.core.control import Store, choose, weights, cast, shock_ready
from aregagochi.core.context import Attention
from aregagochi.core.reactions import GAMES, LEGACY, PROFILES
from aregagochi.core.content import FOLLOW_UP, pairs
from aregagochi.core.visits import ACTS

def open_store():
    folder=config.get_save_dir()
    folder.mkdir(parents=True,exist_ok=True)
    return Store(folder/"control.sqlite3")

class Instance:
    def __init__(self):
        folder=config.get_save_dir()
        folder.mkdir(parents=True,exist_ok=True)
        self.file=(folder/"desktop.lock").open("a+b")
        try:
            if os.name=="nt":
                import msvcrt
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            raise RuntimeError("Арыг уже запущен. Управление: --hub") from None

    def close(self):
        self.file.close()


class Conductor:
    def __init__(self,player,store):
        self.player=player
        self.store=store
        self.updates = None
        self.d=player.director
        self.stats=store.stats()
        self.recent=store.recent()
        self.d.selector=self.select
        # Vary first appearances across restarts without persisting app history.
        opening = store.get("opening")
        self.d.repertoire.opening = opening if type(opening) is int else 0
        store.put("opening", (self.d.repertoire.opening + 1) % 1000000)
        if store.get("settings") is None:
            store.put("settings",{"birthday":time.strftime("%m-%d")})
        self.d.settings=store.settings()
        self.overrides=store.overrides()
        self.started=None
        self.manual=False
        self.visible=0.
        self.event=None
        self.next_poll=self.next_report=0.
        self.reported = None
        self.previous_cpu=time.process_time()
        self.previous_wall=time.monotonic()
        self.workspace=self.output=""
        self.scope=True
        self.factor=1.
        self.attention = Attention()
        self.blocked = False
        self.quiet_until = 0.
        self.pending = None
        self.transient = None

        self.desktop = False
        self.intro_pending = False
        self.rare_prank = False
        self.prank_day = store.get("prank_day", "")
        self.days_left = store.get("prank_days")

    def boot(self, greeting, desktop):
        self.desktop = desktop
        self.intro_pending = desktop and self.store.get("intro_version") != config.APP_VERSION
        self.d.greeting = greeting

    def presented(self):
        """A lock, a failed frame or a debug window must not consume the opening."""
        if self.desktop and self.d.blue_screen and (self.intro_pending or not self.manual):
            if self.intro_pending:
                self.store.put("intro_version", config.APP_VERSION)
                self.intro_pending = False
            self._count_day(reset=True)

    def _count_day(self, reset=False):
        today = time.strftime("%Y-%m-%d")
        if reset or type(self.days_left) is not int:
            self.days_left = self.d.rng.randint(2, 3)
        elif today == self.prank_day:
            return
        else:
            self.days_left = max(0, self.days_left - 1)
        self.prank_day = today
        self.store.put("prank_day", today)
        self.store.put("prank_days", self.days_left)

    def _blue_screen(self, sig):
        d, scene = self.d, self.player.scene
        if not self.desktop or not d.settings["pranks"] or not self.overrides.get("bsod", 1):
            return False
        if d.audience or sig.sharing or sig.defer_install:
            return False
        if sig.idle is not None and sig.idle < 60:
            self._count_day()
        if d.kind or scene.menu_open or self.manual:
            return False
        if not self.intro_pending:
            if (self.days_left != 0 or d.now < 90 or d.greeting or d.monitor
                    or sig.app not in ("", "folders") or sig.music
                    or sig.idle is None or not 10 <= sig.idle < 60
                    or self.updates and (self.updates.busy or self.updates.offer or self.updates.work)):
                return False
            self.rare_prank = True
        d.greeting = False
        self.pending = None
        hour = self.player.hour if self.player.hour is not None else time.localtime().tm_hour
        d.start("intro", hour)
        return True

    def select(self,hour,large=None,category=None):
        due=self.store.get("return_due")
        if due and time.time()>=due and self.overrides.get("191",1)>0 and category is None:
            self.d.returning=True
            return "191"
        self.d.returning=False
        now = time.time()
        pool=weights(now,hour,self.stats,self.recent,self.d.settings,self.overrides,category,large)
        if large is None:
            return choose(pool, self.d.rng)
        scene = self.player.scene
        if scene.last_pet_at is not None and time.monotonic() - scene.last_pet_at > 900:
            scene.pet_streak = 0
        if not large and pool and scene.pet_streak >= 3 and "tea" not in self.recent:
            self.player.scene.pet_streak = 0
            self.d.thanks_due = True
            return "tea"
        if self.recent and not large:
            last = self.recent[0]
            sequel = FOLLOW_UP.get(last)
            age = now - self.stats.get(last, (0,0))[1]
            if (sequel and pool.get(sequel,0)>0 and 0<=age<2700
                    and pairs(f"{last}>{sequel}") and self.d.rng.random()<.45):
                self.d.callback = last
                return sequel
        return cast(pool, self.d.rng, self.recent, self.d.settings, large, self.d.audience, shock_ready(now, self.stats))

    def sense(self, sig, now):
        """Update on a fresh desktop sample or a settings change, never per pixel."""
        from aregagochi.ui.desktop_scene import STATE_DRAG, STATE_PANIC
        scene, d, policy = self.player.scene, self.d, self.attention
        was_public = d.audience
        key = policy.observe(sig, d.settings, now)
        d.audience = policy.audience
        if scene.state == STATE_PANIC:
            if policy.mode != "normal":
                scene.exit_requested = True
            self.blocked = False
            return
        if self.transient and policy.mode == "normal":
            self.cancel()
        if d.kind == "browser" and (d.audience and not was_public or
                                    not d.settings["profanity"] and d.script in ACTS["browser"]):
            self.cancel()
        if d.audience and not was_public:
            d.next_small = min(d.next_small, d.now + 85)
            d.next_big = min(d.next_big, d.now + 150)
        d.observe_monitor(sig.app == "monitor" and d.settings["monitor"] and policy.mode == "normal")
        muted = not self.scope or not d.settings["enabled"]
        if policy.mode != "normal" or muted:
            self.pending = None
            d.greeting = d.monitor = False
            allowed = {"game": "game", "away": "check"}.get(policy.mode)
            role = "game" if key in GAMES else key
            if (not muted and role == allowed and key and not scene.pet.sleeping
                    and not scene.throw_absence and d.now >= d.sleep_until and scene.state != STATE_DRAG):
                self.cancel()
                self.manual = True
                self.transient = key
                d.start(key, time.localtime().tm_hour, policy.phase)
            self.blocked = muted or not allowed or d.kind != allowed
            if not self.blocked and scene.menu_open:
                scene.menu_open = False
            if self.blocked and (d.kind or not scene.invisible):
                self.cancel()
            return
        self.blocked = False
        if now < policy.hold_until or d.now < d.sleep_until or scene.throw_absence or scene.pet.sleeping:
            self.pending = None
            return
        if d.blue_screen and not self.manual and (d.audience or sig.sharing or sig.defer_install
                or self.rare_prank and (sig.app not in ("", "folders") or sig.music)):
            self.cancel()
        if self._blue_screen(sig):
            return
        if key and self.overrides.get(key, 1):
            self.pending = key, now + 25, policy.phase
        if self.pending:
            target, deadline, phase = self.pending
            stale = sig.app == target if phase == "close" else sig.app != target
            if (now > deadline or target == "sax" and not sig.music
                    or target == "159" and not d.audience
                    or (target in PROFILES or target in LEGACY) and (
                        not d.settings["apps"] or stale)):
                self.pending = None
            elif not d.kind and not d.greeting and not scene.menu_open:
                self.pending = None
                self.manual = target in ACTS or target in PROFILES
                d.start(target, time.localtime().tm_hour, phase)


    def cancel(self):
        self.rare_prank = False
        s=self.player.scene
        if self.event and self.started and not self.manual:
            self.store.interrupted(self.event,self.started,time.time(),self.d.costume,self.visible)
        self.pending = self.transient = None
        self.event=self.started=None
        self.d.kind=None
        self.player.mark=None
        s.bubble.hide()
        s.mischief.finish()
        s.invisible=True
        s.stage_rect = None
        s.other_half = None
        s.touch_bounds = None
        s.menu_open = False
        s.manual_placed = False
        s.pending_pet = s.stage_pose = None
        s.bursts.clear()
        s.trail.clear()
        s.particles.clear()
        s.spin=s.hop_height=0
        # «Призвать» и «прогнать» отменяют перерыв после броска.
        s.throw_absence=0.
        s.returned_from_throw=False
        # и обиду: призванный Арыг не должен продолжать уходить за край.
        s.storming=False
        s.leaving_after_slap=False
        # Нейтральная поза: иначе таймер обиды тикает в скрытом режиме по
        # 2 кадра/с, и новый визит начинается с задержкой в десятки секунд.
        from aregagochi.ui.desktop_scene import STATE_PAUSE
        s.state=STATE_PAUSE
        s.state_timer=0.
        s.squash=0.
        self.visible=0.
        self.manual=False

    def poll(self,dt,fps):
        self.next_poll-=dt
        if self.next_poll>0:
            return
        self.next_poll=.5
        self.d.settings=self.store.settings()
        self.overrides=self.store.overrides()
        settings=self.d.settings
        self.player.scene.bubble.allow_profanity=settings["profanity"]
        self.scope=not settings["workspace"] or self.workspace in settings["workspace"].split(",")
        # Consume commands only when present. Idle polls do not start write transactions.
        commands=self.store.take() if self.store.db.execute("select 1 from commands limit 1").fetchone() else []
        from aregagochi.ui.desktop_scene import STATE_PANIC
        if self.player.scene.state == STATE_PANIC:
            return
        if any(action == "shutdown" for action, _ in commands):
            if self.blocked or self.player.scene.invisible:
                self.player.scene.exit_requested = True
            else:
                self.player.scene._request_exit()
            return
        for action,value in commands:
            if action == "install_update" and self.updates and isinstance(value, str):
                self.updates.requested = value
            elif action=="stop":
                self.cancel()
            elif action=="nap":
                self.cancel()
                self.d.nap()
            elif action=="kick":
                # Прогнать: убрать со сцены и не возвращать несколько минут.
                self.cancel()
                self.d.sleep_until=max(self.d.sleep_until,self.d.now+180)
            elif action in ("pause","resume"):
                fresh=self.store.settings()
                fresh["enabled"]=action=="resume"
                self.store.put("settings",fresh)
                settings=self.d.settings=fresh
                if action=="pause":
                    self.cancel()
            elif action == "scale" and value in (-1, 1):
                self.player.scene.step_scale(value)
                self.player.scene.save()
            elif action=="clock":
                self.player.hour=value if type(value)==int and 0<=value<24 else None
            elif action=="factor" and value in (1,5,20):
                self.factor=value
            elif action in ("scene","random","boot","monitor","summon") and settings["enabled"]:
                hour=self.player.hour if self.player.hour is not None else time.localtime().tm_hour
                key=value if action=="scene" else "greeting" if action=="boot" else "monitor" if action=="monitor" else self.select(hour,category=value if action=="random" else None)
                if key in ACTS or key in PROFILES or key in EVENTS and (settings["pranks"] or not EVENTS[key].prank):
                    self.cancel()
                    self.d.sleep_until=0
                    self.manual=action in ("scene","boot","monitor")
                    self.d.start(key,hour)
        blocked_prank=(self.d.kind in ("glitch","taskmgr") or self.d.kind in EVENTS and EVENTS[self.d.kind].prank) and not settings["pranks"]
        if self.d.kind and (not settings["enabled"] or blocked_prank):
            self.cancel()
        now=time.monotonic()
        # Commands are polled before update. Report the first painted frame
        # and the first hidden frame promptly, even on a 2 Hz idle clock.
        progress = self.updates.progress if self.updates else None
        waiting = bool(self.updates and self.updates.waiting)
        snapshot = (self.d.kind, self.player.scene.invisible, self.blocked, self.d.audience,
                    progress is not None, waiting)
        if now>=self.next_report or commands or snapshot != self.reported:
            self.reported = snapshot
            self.next_report = now + (.5 if progress else 5 if self.player.scene.invisible else 1)
            cpu=time.process_time()
            try:
                if os.name == "nt":
                    import psutil
                    rss = psutil.Process().memory_info().rss
                else:
                    pages = int(Path("/proc/self/statm").read_text().split()[1])
                    rss = pages*os.sysconf("SC_PAGE_SIZE")
                ram = round(rss / 1048576, 1)
            except (OSError, AttributeError, ImportError, IndexError, ValueError):
                ram=None
            scene=self.player.scene
            state = ("отключён" if not settings["enabled"]
                     else self.attention.mode if self.blocked
                     else "выброшен" if scene.throw_absence>0
                     else "визит" if self.d.kind
                     else "спит" if self.d.sleep_until>self.d.now
                     else "отсутствует")
            self.store.put("status",dict(pid=os.getpid(),at=time.time(),event=self.d.kind,
                version=config.APP_VERSION,
                state=state,audience=self.d.audience,download=progress,update_waiting=waiting,
                mood=round(self.player.scene.pet.mood),next=max(0,round(max(self.d.sleep_until,min(self.d.next_big,self.d.next_small))-self.d.now)),
                fps=round(fps),cpu=round(100*(cpu-self.previous_cpu)/max(.001,now-self.previous_wall),2),
                ram=ram,workspace=self.workspace,output=self.output,
                scale=scene.pixel_k,x=round(scene.x),y=round(scene.y),visible=not scene.invisible,
                queue=(list(self.d.script[max(0,(self.d.index+1)//2):]) if self.d.kind else [])+list(self.player.scene.behavior.lines),last=self.started or max((last for count,last in self.stats.values()),default=None)))
            self.previous_cpu,self.previous_wall=cpu,now

    def update(self,dt,busy):
        old=self.d.kind
        if self.blocked or not self.d.settings["enabled"] or not self.scope:
            self.player.scene.invisible=True
            return
        if not old and time.monotonic() < self.attention.hold_until:
            self.player.scene.invisible = True
            return
        costume = getattr(self.d, "costume", "auto")
        self.player.update(dt*self.factor,busy)
        kind=self.d.kind
        if kind and self.event!=kind:
            if self.event and self.started and not self.manual:
                self.store.interrupted(self.event, self.started, time.time(), costume, self.visible)
            self.event=kind
            self.started=time.time()
            self.visible=0.
        if kind:
            self.visible+=dt
        elif old and self.started is not None:
            self.rare_prank = False
            self.d.rest()
            if not self.manual:
                self.store.finish(old,self.started,time.time(),self.d.costume if self.d.settings["costume"]=="auto" else self.d.settings["costume"],self.visible)
                if old=="191":
                    if getattr(self.d,"returning",False):
                        self.store.put("return_due",None)
                    else:
                        self.store.put("return_due",time.time()+86400)
                        self.d.sleep_until=self.d.now+1800
                self.player.scene.save()
                self.stats=self.store.stats()
                self.recent=self.store.recent()
            self.manual=False
            self.transient=None
            self.started=self.event=None
