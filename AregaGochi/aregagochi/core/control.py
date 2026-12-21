"""Private local SQLite store, versioned schema and transactional command mailbox."""
import json
import math
import sqlite3
import time
from datetime import datetime
from aregagochi import config
from aregagochi.core.catalog import EVENTS, BY_NUMBER, PARENTS

DEFAULTS = dict(afk=True, idle_minutes=5, apps=True, cinema_titles=False, music=True, audience="auto",
                enabled=True, frequency=1., major=1., duration=1., intensity=1., chaos=1., dialogue=1.,
                clones=5, speed=1., reading=1., profanity=True, sound=False, volume=.3, night=True,
                cursor=True, monitor=True, pranks=True, games=True, costume="auto", output="", workspace="",
                birthday="01-01", rarity=[60,25,10,4,1], hidden=False)
SYSTEM = {"monitor","greeting"}
class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path,timeout=3)
        self.db.row_factory = sqlite3.Row
        version = self.db.execute("pragma user_version").fetchone()[0]
        if version > 2:
            raise ValueError("База создана более новой версией Арыга")
        if not version:
            self.db.executescript("""
            BEGIN;
            CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS performances(id INTEGER PRIMARY KEY, event TEXT NOT NULL, started REAL, ended REAL, costume TEXT, visible REAL);
            CREATE INDEX IF NOT EXISTS by_event ON performances(event,ended);
            CREATE TABLE IF NOT EXISTS commands(id INTEGER PRIMARY KEY, at REAL, action TEXT, value TEXT);
            PRAGMA user_version=1;
            COMMIT;
            """)

        if version < 2:
            with self.db:
                self.db.execute("create table if not exists interruptions(id integer primary key,event text,started real,ended real,costume text,visible real)")
                self.db.execute("pragma user_version=2")

    def interrupted(self,event,start,end,costume,visible):
        with self.db:
            self.db.execute("insert into interruptions(event,started,ended,costume,visible) values(?,?,?,?,?)",
                            (event,start,end,costume,visible))

    def get(self,key,default=None):
        row=self.db.execute("select value from kv where key=?",(key,)).fetchone()
        try:
            return json.loads(row[0]) if row else default
        except (TypeError, ValueError, RecursionError):
            return default

    def put(self,key,value):
        with self.db:
            self.db.execute("insert or replace into kv values(?,?)",(key,json.dumps(value,ensure_ascii=False)))

    def settings(self):
        values = self.get("settings")
        result = dict(DEFAULTS)
        if not isinstance(values, dict):
            return result
        for name, fallback in DEFAULTS.items():
            value = values.get(name)
            if type(fallback) is float:
                low, high = (0, 1) if name == "volume" else (.2, 5)
                if type(value) in (int, float) and low <= value <= high:
                    result[name] = value
            elif name == "rarity":
                if (isinstance(value, list) and len(value) == len(fallback) and
                        all(type(v) in (int, float) and 0 <= v <= 10000 for v in value)):
                    result[name] = value
            elif name == "audience":
                if value in ("auto", "on", "quiet"):
                    result[name] = value
            elif type(value) is type(fallback):
                if name == "clones":
                    value = max(0, min(12, value))
                elif name == "idle_minutes":
                    value = max(2, min(60, value))
                result[name] = value
        return result

    def overrides(self):
        values = self.get("weights")
        if not isinstance(values, dict):
            return {}
        return {k: v for k, v in values.items() if type(v) in (int, float) and 0 <= v <= 10000}

    def send(self,action,value=None):
        with self.db:
            self.db.execute("insert into commands(at,action,value) values(?,?,?)",(time.time(),action,json.dumps(value)))

    def take(self):
        with self.db:
            self.db.execute("begin immediate")
            rows=self.db.execute("select action,value from commands where at>? order by id",(time.time()-60,)).fetchall()
            self.db.execute("delete from commands")
        return [(action,json.loads(value)) for action,value in rows]

    def drop(self,*actions):
        """Убрать из очереди команды, которые уже некому исполнять.

        Нужен перезапуску: старый процесс мог не успеть прочитать shutdown,
        и новый Арыг выключился бы от чужой команды.
        """
        if not actions:
            return
        with self.db:
            self.db.executemany("delete from commands where action=?",[(a,) for a in actions])

    def finish(self,event,start,end,costume,visible):
        with self.db:
            self.db.execute("insert into performances(event,started,ended,costume,visible) values(?,?,?,?,?)",
                            (event,start,end,costume,visible))

    def stats(self):
        return {r[0]:(r[1],r[2]) for r in self.db.execute("select event,count(*),max(ended) from performances group by event")}

    def recent(self):
        return [r[0] for r in self.db.execute("select event from performances where event not in ('monitor','greeting') group by event order by max(id) desc limit 10")]

def shock_ready(now, stats):
    return all(key not in stats or now-stats[key][1] >= config.MISCHIEF_SHOCK_COOLDOWN[0]
               for key in config.MISCHIEF_SHOCK_KINDS)


def weights(now,hour,stats,recent,settings,overrides,category=None,large=None):
    result={}
    day=datetime.fromtimestamp(now)
    shocks = shock_ready(now, stats)
    for event in EVENTS.values():
        key,n=event.id,event.number
        if key == "bsod":  # Scheduled separately, even when other pranks are eligible.
            continue
        if key in config.MISCHIEF_SHOCK_KINDS and not shocks:
            continue
        multiplier=overrides.get(key,1.)
        if not multiplier or key in SYSTEM or n==159 or (category and event.category!=category):
            continue
        if large is not None and large != (event.clones >= 3 or event.rarity >= 3):
            continue
        if event.prank and not settings["pranks"] or event.clones>settings["clones"] or 141<=n<=147 and not settings["cursor"]:
            continue
        if n in (138,172,173,174,175) and hour>=5 or n==161 and not 5<=hour<8:
            continue
        if n in (162,163,164,165,166) and not 5<=hour<12 or n in (167,168) and not 12<=hour<17:
            continue
        if n in (169,170,171) and hour<17 or n==176 and day.weekday()<5 or n==177 and day.weekday()!=0 or n==178 and day.weekday()!=4 or n==179 and day.strftime("%m-%d")!=settings["birthday"]:
            continue
        if n in PARENTS:
            parent=stats.get(BY_NUMBER[PARENTS[n]].id)
            if not parent or now-parent[1]<86400:
                continue
        count,last=stats.get(key,(0,0))
        age=now-last
        if count and age<event.cooldown:
            continue
        cat_hits=sum(EVENTS[k].category==event.category for k in recent[:4] if k in EVENTS)
        recovery=min(1.,age/(event.cooldown*4)) if count else 1.
        if 148 <= n <= 160 or event.category == "Живые диалоги":
            multiplier *= settings["dialogue"]
        result[key] = multiplier*recovery/(1+cat_hits)/math.sqrt(1+count)
    fresh={k:v for k,v in result.items() if k not in recent}
    pool=fresh or {k:result[k] for k in reversed(recent) if k in result}
    buckets={}
    for k,v in pool.items():
        r=EVENTS[k].rarity
        buckets[r]=buckets.get(r,0)+v
    return {k:v/buckets[EVENTS[k].rarity]*settings["rarity"][EVENTS[k].rarity]*
            (settings["chaos"] if EVENTS[k].rarity>=2 else 1.) for k,v in pool.items()}

def cast(pool, rng, recent, settings, large, audience=False, shocks=True):
    """Occasional unscripted visits and ensembles alongside the numbered catalogue."""
    if not pool:
        return None
    if large:
        extras = ["mob", "notice"] if settings["clones"] >= 3 else []
        chance = .68 if audience else .32
    else:
        extras = ["watch", "watch", "cameo", "twin", "tantrum", "note", "tea", "butter"]
        if settings["pranks"] and shocks:
            extras += ["taskmgr", "glitch"]
        if not settings["clones"]:
            extras.remove("twin")
        chance = .35
    available = [key for key in extras if key not in recent]
    if available and rng.random() < chance:
        return rng.choice(available)
    if "joke" in pool:
        pool["joke"] *= 5
    return choose(pool, rng)


def choose(pool,rng):
    return rng.choices(list(pool),list(pool.values()))[0] if pool and sum(pool.values()) else None
