"""Local profile statistics and explicit optional RetroAchievements sync.
No network activity or background jobs are needed for the local summary.
"""
import datetime as dt
import json,re,time
from pathlib import Path
from urllib.parse import unquote,urlencode
from urllib.request import Request,urlopen
import retrolinux_profiles as p
CONSOLES={"NES":"Nintendo NES","SNES":"Super Nintendo","MegaDrive":"Mega Drive","MasterSystem":"Master System","PS1":"PlayStation","N64":"Nintendo 64","Saturn":"Sega Saturn","PS2":"PlayStation 2","PS3":"PlayStation 3","Xbox360":"Xbox 360"}
def title(k):
    console,_,file=unquote(k).partition(":")
    return CONSOLES.get(console,console),Path(file).stem
def duration(seconds):
    seconds=max(0,int(seconds))
    return f"{seconds//3600}h {(seconds%3600)//60:02d}min" if seconds>=3600 else f"{seconds//60}min"
def monthly(pid=None):
    result={}
    for line in p.read(p.profile(pid)/"play-months.tsv").splitlines():
        try:
            key,value=line.split("\t");value=int(value)
            if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",key) and 0<=value<=10**12:result[key]=value
        except ValueError:continue
    return result
def record_month(pid,elapsed,end=None):
    end=dt.datetime.fromtimestamp(time.time() if end is None else end)
    seconds=max(0,int(elapsed))
    start=end-dt.timedelta(seconds=seconds);data=monthly(pid)
    # Split by local calendar month; older aggregate history is never fabricated.
    while start<end:
        nxt=(start.replace(day=28,hour=0,minute=0,second=0,microsecond=0)+dt.timedelta(days=4)).replace(day=1)
        stop=min(nxt,end);key=start.strftime("%Y-%m")
        data[key]=data.get(key,0)+int((stop-start).total_seconds());start=stop
    p.atomic(p.profile(pid)/"play-months.tsv","".join(f"{k}\t{v}\n" for k,v in sorted(data.items())))
def username(pid=None):
    return p.settings(p.retroarch_config(pid)).get("cheevos_username","")
def ra_cache(pid=None):
    u=username(pid)
    try:
        account,at,count,hard,soft=p.read(p.profile(pid)/"ra-stats.tsv").split("\t")
        if not u or account.casefold()!=u.casefold():return None
        numbers=[int(v) for v in (at,count,hard,soft)]
        if any(v<0 for v in (numbers[0],numbers[2],numbers[3])) or numbers[1]<-1:return None
        return dict(at=numbers[0],achievements=numbers[1],hardcore=numbers[2],softcore=numbers[3])
    except (ValueError,TypeError):return None
def summary(pid=None):
    h=p.history(pid);games=[];by={}
    for k,(last,seconds,count,*_) in h.items():
        if count<=0 or seconds<0:continue
        console,name=title(k)
        if not name:continue
        games.append(dict(name=name,console=console,seconds=seconds,count=count,last=last))
        by[console]=by.get(console,0)+seconds
    ranked=sorted(games,key=lambda g:(-g["seconds"],g["name"]))
    recent=sorted(games,key=lambda g:-g["last"])
    from retrolinux_participation import summary as multiplayer
    multi_count,multi_seconds=multiplayer(pid)
    return dict(multiplayer_sessions=multi_count,multiplayer_seconds=multi_seconds,seconds=sum(g["seconds"] for g in games),sessions=sum(g["count"] for g in games),games=len(games),
        favorite=ranked[0]["name"] if ranked else "—",console=max(by,key=lambda k:by[k]) if by and max(by.values())>0 else "—",
        last=recent[0]["name"] if recent else "—",top=ranked[:5],recent=recent[:5],consoles=by,
        months=monthly(pid),created=p.read(p.profile(pid)/"created-at"),ra=ra_cache(pid))
class NoRedirect(__import__('urllib.request',fromlist=['HTTPRedirectHandler']).HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def sync(pid=None,fetch=None):
    """The read-only token client owns all account sync (no separate key)."""
    import retrolinux_ra as ra
    pid=pid or p.active()
    ra.games(pid,fetch=ra.request if fetch is None else lambda _pid,endpoint,**args:fetch(endpoint,args))
    return ra_cache(pid)
