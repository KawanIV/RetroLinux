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
        if any(v<0 for v in numbers):return None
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
    """Explicit, bounded HTTPS requests. Do not log request URLs or secrets."""
    u=username(pid);key=p.read(p.profile(pid)/"ra-web-key")
    if not u or not key:raise ValueError("Configure o usuário e a chave Web API primeiro.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,128}",key):raise ValueError("Chave Web API inválida.")
    deadline=time.monotonic()+35
    def get(endpoint,**args):
        if time.monotonic()>=deadline:raise ValueError("Tempo limite da sincronização.")
        if fetch:return fetch(endpoint,args)
        from urllib.request import build_opener
        params=urlencode({"u":u,"y":key,**args})
        req=Request("https://retroachievements.org/API/"+endpoint+".php?"+params,headers={"User-Agent":"RetroLinux/0.1-R11.5"})
        try:
            with build_opener(NoRedirect()).open(req,timeout=min(6,max(1,deadline-time.monotonic()))) as response:
                return json.loads(response.read(2*1024*1024))
        except Exception:raise ValueError("RetroAchievements indisponível ou chave inválida.") from None
    try:
        points=get("API_GetUserPoints");hard=int(points["Points"]);soft=int(points["SoftcorePoints"])
        offset=0;awards=0;expected=None;seen=set()
        while True:
            page=get("API_GetUserCompletionProgress",c=500,o=offset);total=int(page["Total"]);rows=page["Results"]
            if expected is None:expected=total
            if total!=expected or not 0<=total<=10000 or not isinstance(rows,list) or len(rows)>500:raise ValueError
            for r in rows:
                ident=int(r["GameID"])
                if ident in seen:raise ValueError
                seen.add(ident);awards+=max(int(r["NumAwarded"]),int(r["NumAwardedHardcore"]))
            offset+=len(rows)
            if offset>=total:break
            if not rows:raise ValueError
        if offset!=expected or min(hard,soft,awards)<0:raise ValueError
    except (ValueError,TypeError,KeyError,OverflowError):raise ValueError("Não foi possível sincronizar todas as estatísticas.") from None
    # No account secret in the cache. Cache only complete results.
    p.atomic(p.profile(pid)/"ra-stats.tsv",f"{u}\t{int(time.time())}\t{awards}\t{hard}\t{soft}\n")
    return ra_cache(pid)
