"""Advance the live director from beat to beat without opening a window."""
import random
from collections import Counter
from aregagochi.core.catalog import EVENTS, RARITIES
from aregagochi.core.control import DEFAULTS, cast, weights
from aregagochi.core.visits import Director

def simulate_tour(days,seed,intensity=1):
    rng=random.Random(seed)
    d=Director(rng)
    settings={**DEFAULTS,"intensity":intensity}
    d.settings=settings
    d.scale=intensity
    recent=[]
    stats={}
    epoch=1767225600
    return_due=None
    d.returning=False
    def select(hour,large):
        nonlocal return_due
        d.returning=return_due is not None and epoch+d.now>=return_due
        if d.returning:
            return "191"
        pool=weights(epoch+d.now,hour,stats,recent,settings,{},large=large)
        return cast(pool, rng, recent, settings, large)
    d.selector=select
    d.greeting=True
    visible=repeats=0
    end=days*86400
    while d.now<end:
        hour=int(d.now//3600)%24
        if d.kind:
            key=d.kind
            phase,remaining=d.beats[d.index]
            dt=min(remaining-d.elapsed,end-d.now)
            visible+=dt
            d.tick(dt,hour)
            if d.kind is None:
                repeats+=int(key in recent)
                if key=="191":
                    return_due=None if d.returning else epoch+d.now+86400
                    if return_due:d.sleep_until=d.now+1800
                count,_=stats.get(key,(0,0))
                stats[key]=(count+1,epoch+d.now)
                if key!="greeting":recent=([key]+[k for k in recent if k!=key])[:10]
        else:
            dt=min(end-d.now,max(.01,max(d.sleep_until,min(d.next_small,d.next_big))-d.now))
            d.tick(dt,int((d.now+dt)//3600)%24)
    counts=Counter()
    for k,(n,_) in stats.items():
        counts[RARITIES[EVENTS[k].rarity] if k in EVENTS else "интермедия"]+=n
    return dict(days=days,seed=seed,events=sum(counts.values()),unique=len(stats),
                absent=round(100*(1-visible/end),2),repeats10=repeats,rarities=dict(counts))
