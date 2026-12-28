"""Read-only RetroAchievements client, using the rcheevos rapi wire protocol.
No separate Web API key, award submission, or network activity in the renderer.
Reference: https://github.com/RetroAchievements/rcheevos/tree/master/src/rapi
"""
import fcntl,json,os,re,sys,time,tempfile,urllib.parse,urllib.request,subprocess
from pathlib import Path
import retrolinux_profiles as p
from retrolinux_stats import NoRedirect

CONSOLES={1:"Mega Drive",3:"Super Nintendo",7:"Nintendo NES",11:"Master System",12:"PlayStation",39:"Sega Saturn",2:"Nintendo 64",21:"PlayStation 2"}
# Only the consoles shipped by RetroLinux.
SYSTEM_IDS={"MegaDrive":1,"SNES":3,"NES":7,"MasterSystem":11,"PS1":12,"Saturn":39,"N64":2,"PS2":21}
LIMIT=90
def route(page):
    parts=page.split(":");kind=parts[0]
    pid=parts[1] if len(parts)>1 else p.active()
    if not p.valid(pid) or (pid!="default" and not (p.profile(pid)/"name").is_file()):raise ValueError("Perfil indisponível.")
    gid=int(parts[2]) if kind=="ra-game" else None
    offset=int(parts[-1]) if (kind=="ra-game" and len(parts)==4) or (kind=="ra-games" and len(parts)==3) else 0
    if gid is not None and gid<=0 or not 0<=offset<=100000:raise ValueError("Página inválida.")
    return kind,pid,gid,offset

def cfg(pid):return p.settings(p.retroarch_config(pid))
def identity(pid):
    c=cfg(pid);return c.get("cheevos_username",""),c.get("cheevos_token","")
def connected(pid):return bool(all(identity(pid))) and cfg(pid).get("cheevos_enable")=="true"
def request(pid,endpoint,*,paused=False,**args):
    user,token=identity(pid)
    if not user or not token:raise ValueError("Entre com usuário e senha primeiro.")
    from retrolinux_performance import game_active
    if game_active() and not paused:raise ValueError("Sincronização pausada durante o jogo.")
    if endpoint not in ("login2","allprogress","gameinfolist","achievementsets","unlocks","patch"):raise ValueError("Consulta inválida.")
    fields={"r":endpoint,**args}
    if endpoint!="gameinfolist":fields.update(u=user,t=token)
    try:
        req=urllib.request.Request("https://retroachievements.org/dorequest.php",data=urllib.parse.urlencode(fields).encode(),headers={"User-Agent":"RetroLinux/0.1.13.0","Accept":"application/json"})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=6) as r:
            raw=r.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:raise ValueError
        d=json.loads(raw)
        if not isinstance(d,dict) or d.get("Success") is not True:raise ValueError
        return d
    except (OSError,ValueError,TypeError):raise ValueError("Serviço indisponível ou sessão expirada. Tente novamente ou reconecte a conta.") from None

def cached(pid,name):
    try:
        d=json.loads(p.read(p.profile(pid)/name))
        return d if d.get("schema")==2 and identity(pid)[0] and d.get("account","").casefold()==identity(pid)[0].casefold() else {}
    except (ValueError,TypeError,AttributeError):return {}
def cache(pid,name,items,expected=None,**meta):
    user,token=identity(pid)
    if not user or not token or expected is not None and (user,token)!=expected:raise ValueError("A conta foi alterada.")
    p.atomic(p.profile(pid)/name,json.dumps({"schema":2,"account":user,"at":int(time.time()),"date":time.strftime("%d/%m %H:%M"),"items":items,**meta},ensure_ascii=False))
def number(v):
    if isinstance(v,bool):raise ValueError("Resposta inválida.")
    n=int(v)
    if not 0<=n<=2**32-1:raise ValueError("Resposta inválida.")
    return n
def clean(v,n=160):return str(v or "").replace("\r"," ").replace("\n"," ").replace("\t"," ")[:n]
def record_score(pid,d,expected=None):
    # Login score is account-wide; the count is only the successfully queried consoles.
    hard,soft=number(d.get("Score",0)),number(d.get("SoftcoreScore",0))
    cache(pid,"ra-score.json",[],expected,hard=hard,soft=soft)
    refresh_stats(pid,expected)
def refresh_stats(pid,expected=None):
    score=cached(pid,"ra-score.json")
    if not score:return
    data=cached(pid,"ra-games.json")
    u,t=identity(pid)
    if not u or not t or expected is not None and (u,t)!=expected:return
    count=sum(g["earned"] for g in data.get("items",[])) if data else -1
    p.atomic(p.profile(pid)/"ra-stats.tsv",f'{u}\t{score["at"]}\t{count}\t{score["hard"]}\t{score["soft"]}\n')
def icon_url(v,folder):
    # Only official media URLs; do not follow redirects or send credentials with artwork.
    v=str(v or "")
    if re.fullmatch(r"/?(?:Images|Badge)/[A-Za-z0-9_-]+\.png",v):
        v="https://media.retroachievements.org/"+v.lstrip("/")
    if re.fullmatch(r"https://media\.retroachievements\.org/"+folder+r"/[A-Za-z0-9_-]+\.png",v):return v
    return ""
def art(pid,key,url):
    from retrolinux_performance import game_active
    if game_active():return
    if not url or not re.fullmatch(r"(?:game-\d+|badge-\d+-[01])",key):return
    target=p.profile(pid)/"ra-art"/(key+".png")
    if target.is_file():return
    try:
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        # Bound disk use. Images are never fetched in gameplay or during SDL drawing.
        if sum(1 for _ in target.parent.glob("*.png"))>=1500:return
        req=urllib.request.Request(url,headers={"User-Agent":"RetroLinux/0.1.13.0"})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=2) as r:raw=r.read(512*1024+1)
        if not 24<=len(raw)<=512*1024 or raw[:8]!=b"\x89PNG\r\n\x1a\n":return
        w,h=int.from_bytes(raw[16:20],"big"),int.from_bytes(raw[20:24],"big")
        if not (0<w<=1024 and 0<h<=1024):return
        fd,tmp=tempfile.mkstemp(dir=target.parent)
        try:
            with os.fdopen(fd,"wb") as f:f.write(raw)
            os.replace(tmp,target)
        finally:Path(tmp).unlink(missing_ok=True)
    except OSError:pass
def image_key(x,kind):
    return f'game-{x["id"]}' if kind=="game" else f'badge-{x["id"]}-{int(x["earned"])}'
def page_art(pid,items,kind):
    # Read the first 4 visible images promptly; let a single low-priority worker
    # retrieve the rest of the current page, never while gameplay is active.
    for x in items[:4]:art(pid,image_key(x,kind),x.get("icon",""))
    jobs=[(image_key(x,kind),x["icon"]) for x in items[4:LIMIT] if x.get("icon") and not (p.profile(pid)/"ra-art"/(image_key(x,kind)+".png")).is_file()]
    if not jobs:return
    try:
        cache(pid,"ra-art-jobs.json",jobs)
        subprocess.Popen(["nice","-n","10",sys.executable,str(Path(__file__)),"art-page",pid],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    except (OSError,ValueError):pass
def art_worker(pid):
    from retrolinux_performance import game_active
    with (p.profile(pid)/"ra-art.lock").open("a") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        expected=identity(pid)
        first=cached(pid,"ra-art-jobs.json")
        for key,url in first.get("items",[])[:LIMIT]:
            if game_active() or identity(pid)!=expected:return
            if not re.fullmatch(r"game-\d+|badge-\d+-[01]",key):continue
            art(pid,key,icon_url(url,"Images" if key.startswith("game-") else "Badge"))

def games(pid,fetch=request,console=None,include_gid=None):
    expected=identity(pid);previous=cached(pid,"ra-games.json");old={g["id"]:g for g in previous.get("items",[])}
    result=dict(old);done=set(previous.get("consoles",[]));errors=[];successes=0
    deadline=time.monotonic()+65
    for cid in ([console] if console in CONSOLES else CONSOLES):
        try:
            if time.monotonic()>deadline:raise ValueError
            d=fetch(pid,"allprogress",c=cid)["Response"]
            if not isinstance(d,dict) or len(d)>30000:raise ValueError
            entries={}
            for gid,v in d.items():
                gid=number(gid);total=number(v.get("Achievements",0));hard=number(v.get("UnlockedHardcore",0));soft=number(v.get("Unlocked",0))
                earned=max(soft,hard)
                if gid and (earned or gid==include_gid or gid in old):
                    g=old.get(gid,{})
                    entries[gid]=dict(id=gid,console=cid,name=g.get("name",f"Jogo {gid}"),icon=g.get("icon",""),earned=earned,hard=hard,total=total)
            # Keep other console data intact; remove stale entries only for successful console.
            result={k:v for k,v in result.items() if v.get("console")!=cid};result.update(entries);done.add(cid);successes+=1
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
            errors.append(cid)
            if not done and len(errors)>=2:break
    if not successes:raise ValueError("Não foi possível consultar o progresso. Dados anteriores preservados.")
    missing=[g for g in result.values() if not g.get("icon") or g["name"]==f'Jogo {g["id"]}']
    # Bounded batches, with the remaining titles fetched on a later sync.
    for i in range(0,min(len(missing),360),LIMIT):
        if time.monotonic()>deadline:break
        part=missing[i:i+LIMIT]
        try:
            rows=fetch(pid,"gameinfolist",g=",".join(str(g["id"]) for g in part))["Response"]
            if not isinstance(rows,list):raise ValueError
            for x in rows:
                gid=number(x["ID"])
                if gid in result:
                    result[gid].update(name=clean(x["Title"]),icon=icon_url(x.get("ImageUrl") or x.get("ImageIcon"),"Images"))
        except (ValueError,TypeError,KeyError,AttributeError):continue
    items=sorted(result.values(),key=lambda g:(-g["earned"],g["name"].casefold(),g["id"]))
    cache(pid,"ra-games.json",items,expected,consoles=sorted(done),partial=bool(errors) or len(done)<len(CONSOLES))
    try:record_score(pid,fetch(pid,"login2"),expected)
    except (ValueError,KeyError,TypeError):refresh_stats(pid,expected)
    return items
def detail(pid,gid,fetch=request,images=True):
    if gid<=0:raise ValueError("Jogo inválido.")
    expected=identity(pid)
    d=fetch(pid,"achievementsets",g=gid)
    if number(d["GameId"])!=gid:raise ValueError("Jogo não corresponde à consulta.")
    result=[];seen=set()
    for s in d["Sets"]:
        sid=number(s["GameId"])
        normal={number(x) for x in fetch(pid,"unlocks",g=sid,h=0)["UserUnlocks"]}
        hard={number(x) for x in fetch(pid,"unlocks",g=sid,h=1)["UserUnlocks"]}
        for x in s["Achievements"]:
            aid=number(x["ID"])
            if aid in seen or number(x.get("Flags",3))!=3:continue
            seen.add(aid);earned=aid in normal or aid in hard
            url=x.get("BadgeURL" if earned else "BadgeLockedURL")
            if not url and re.fullmatch(r"[A-Za-z0-9_-]+",str(x.get("BadgeName",""))):
                url="/Badge/"+x["BadgeName"]+("" if earned else "_lock")+".png"
            result.append(dict(id=aid,name=clean(x["Title"]),desc=clean(x.get("Description"),400),points=number(x["Points"]),earned=earned,hardcore=aid in hard,subset=clean(s.get("Title")),icon=icon_url(url,"Badge")))
            if len(result)>5000:raise ValueError("Conjunto de conquistas muito grande.")
    cache(pid,f"ra-game-{gid}.json",result,expected,title=clean(d["Title"]),console=number(d["ConsoleId"]))
    # Include a recognized, played game even if allprogress has no entry for it yet.
    history=cached(pid,"ra-games.json")
    if result and history and not any(g["id"]==gid for g in history.get("items",[])):
        history["items"].append(dict(id=gid,console=number(d["ConsoleId"]),name=clean(d["Title"]),icon=icon_url(d.get("ImageIconUrl"),"Images"),earned=sum(a["earned"] for a in result),hard=sum(a["hardcore"] for a in result),total=len(result)))
        cache(pid,"ra-games.json",history["items"],expected,consoles=history.get("consoles",[]),partial=history.get("partial",True))
        refresh_stats(pid,expected)
    if images:page_art(pid,result,"badge")
    return result
def rows(page,row):
    from retrolinux_r125 import account_status
    kind,pid,gid,offset=route(page)
    try:(p.profile(pid)/"ra-web-key").unlink(missing_ok=True)
    except OSError:pass
    if p.is_guest(pid):row("","Visitante","","Use um perfil local para vincular conquistas.");return
    c=cfg(pid)
    if kind in ("retrolinux-achievements","ra"):
        row("username","Usuário",p.read(p.profile(pid)/"ra-username",c.get("cheevos_username","Não informado")),"Conta RetroAchievements.","text")
        status=account_status(pid)
        shown="Conectado" if connected(pid) and status.startswith("Conta verificada") else "Não verificado" if connected(pid) else "Conectar"
        row("connect","Senha",shown,status+". Digite a senha para autenticar; ela não será armazenada.","secret")
        row("hardcore","Hardcore",c.get("cheevos_hardcore_mode_enable","false"),"Desativa estados de retomada e trapaças nos jogos compatíveis.","choice")
        row("ra-games:"+pid,"Conquistas","Ver conquistas","Consulte jogos e conquistas desbloqueadas ou bloqueadas.","page")
    elif kind=="ra-games":
        if not connected(pid):row("ra:"+pid,"Conectar conta","Entrar","Informe usuário e senha; nenhuma chave de API é necessária.","page");return
        d=cached(pid,"ra-games.json")
        try:last=int(p.read(p.profile(pid)/"ra-full-sync-at","0"))
        except ValueError:last=0
        if (not d or len(d.get("consoles",[]))<len(CONSOLES)) and time.time()-last>900:
            try:
                p.atomic(p.profile(pid)/"ra-full-sync-at",str(int(time.time())))
                games(pid);d=cached(pid,"ra-games.json")
            except (ValueError,OSError):pass
        sc=cached(pid,"ra-score.json")
        row("refresh-games","Sincronizar",f'{sc["hard"]} pts Hardcore' if sc else "Atualizar",("Pontos casual: "+str(sc["soft"])+". " if sc else "")+("Última consulta: "+d["date"]+". " if d else "Sem dados locais. ")+("Cobertura parcial dos consoles." if d.get("partial") else "Progresso dos consoles do RetroLinux."))
        items=d.get("items",[]);visible=items[offset:offset+LIMIT]
        page_art(pid,visible,"game")
        for g in visible:
            info=cached(pid,f'ra-game-{g["id"]}.json');pts=sum(a["points"] for a in info.get("items",[]) if a["earned"])
            row(f'ra-game:{pid}:{g["id"]}',g["name"],f'{g["earned"]}/{g["total"]}',CONSOLES.get(g.get("console"),"Console")+" • "+str(g["hard"])+" Hardcore"+(f" • {pts} pts no conjunto consultado" if info else "")+". Abra para ver as conquistas.","page")
        if offset:row(f"ra-games:{pid}:{max(0,offset-LIMIT)}","Página anterior","","Mais jogos.","page")
        if offset+LIMIT<len(items):row(f"ra-games:{pid}:{offset+LIMIT}","Próxima página","","Mais jogos.","page")
        if not items:row("","Nenhum jogo com progresso","","Jogue um título compatível e sincronize. Se estiver offline, os dados já consultados continuam disponíveis.")
        row("ra:"+pid,"Conta RetroAchievements","Configurar","Altere a conta ou o modo Hardcore.","page")
        row("ra-advanced:"+pid,"Opções da conta","","Verificar conexão ou desconectar.","page")
    elif kind=="ra-game":
        d=cached(pid,f"ra-game-{gid}.json")
        if not d and connected(pid):
            try:detail(pid,gid);d=cached(pid,f"ra-game-{gid}.json")
            except (ValueError,KeyError,TypeError):pass
        items=d.get("items",[]);earned=sum(bool(a["earned"]) for a in items)
        row("refresh-game",d.get("title","Atualizar conquistas"),f"{earned}/{len(items)}" if d else "Consultar",("Pontos: "+str(sum(a["points"] for a in items if a["earned"]))+". " if d else "")+("Última consulta: "+d["date"] if d else "Não foi possível consultar este jogo."))
        visible=items[offset:offset+LIMIT];page_art(pid,visible,"badge")
        for a in visible:
            row(f'ra-badge:{pid}:{a["id"]}:{int(a["earned"])}',a["name"],("Hardcore" if a["hardcore"] else "Desbloqueada" if a["earned"] else "Bloqueada")+" • "+str(a["points"])+" pts",a["desc"]+(" • "+a["subset"] if a["subset"] else ""),"info")
        if offset:row(f"ra-game:{pid}:{gid}:{max(0,offset-LIMIT)}","Página anterior","","Mais conquistas.","page")
        if offset+LIMIT<len(items):row(f"ra-game:{pid}:{gid}:{offset+LIMIT}","Próxima página","","Mais conquistas.","page")
        if not items:row("","Nenhuma conquista consultada","","Selecione atualizar quando estiver conectado.")
    elif kind=="ra-advanced":
        row("verify","Verificar conexão","Consultar",account_status(pid))
        row("logout","Desconectar","Confirmar","Remove apenas a conta deste perfil.","choice")
def act(page,k,v):
    import retrolinux_r125 as old
    kind,pid,gid,offset=route(page)
    if p.is_guest(pid):raise ValueError("Use um perfil local.")
    if k=="refresh":return ""
    if k=="username":
        name=v.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name):raise ValueError("Usuário inválido.")
        existing=cfg(pid).get("cheevos_username","")
        if existing.casefold()!=name.casefold():
            old.cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_token":"","cheevos_password":""},pid);clear(pid)
        p.atomic(p.profile(pid)/"ra-username",name+"\n")
        if existing.casefold()!=name.casefold() or not cfg(pid).get("cheevos_token"):p.atomic(p.profile(pid)/"ra-status","Aguardando senha\n")
        return "Selecione Senha para conectar."
    if k=="connect":return old.verify_account(v,pid=pid)
    if k=="verify":return old.verify_account(pid=pid)
    if k=="hardcore" and v in ("true","false"):old.cfg_update({"cheevos_hardcore_mode_enable":v},pid);return "Preferência salva."
    if k=="logout" and v=="yes":
        old.cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_password":"","cheevos_token":"","cheevos_hardcore_mode_enable":"false"},pid);clear(pid);(p.profile(pid)/"ra-username").unlink(missing_ok=True);(p.profile(pid)/"ra-status").unlink(missing_ok=True);return "Conta desconectada."
    if k=="logout" and v=="cancel":return "Cancelado."
    if k=="refresh-games":
        p.atomic(p.profile(pid)/"ra-full-sync-at",str(int(time.time())));games(pid);return "Conquistas atualizadas."
    if k=="refresh-game" and gid is not None:detail(pid,gid);return "Conquistas atualizadas."
    raise ValueError("Ação indisponível.")
def clear(pid):
    for path in [p.profile(pid)/n for n in ("ra-web-key","ra-stats.tsv","ra-games.json","ra-score.json","ra-art-jobs.json","ra-full-sync-at")]+list(p.profile(pid).glob("ra-game-*.json")):path.unlink(missing_ok=True)
def identified_game(line):
    if not re.search(r"\[(?:cheevos|rc?heevos|rcheevos)\]",line,re.I):return 0
    m=re.search(r"\bGame (\d+) loaded, hardcore\b",line,re.I) or re.search(r"\bIdentified game: (\d+)\b",line,re.I)
    return int(m[1]) if m else 0

def after_game(pid,system,gid=0):
    if not connected(pid) or system not in SYSTEM_IDS:return
    lock=p.profile(pid)/"ra-sync.lock";lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open("a") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        try:
            games(pid,console=SYSTEM_IDS[system],include_gid=gid)
            if gid:detail(pid,gid,images=False)
        except (ValueError,TypeError,KeyError,OSError):pass
if __name__=="__main__" and len(sys.argv)==5 and sys.argv[1]=="after-game":
    after_game(sys.argv[2],sys.argv[3],int(sys.argv[4]))

elif __name__=="__main__" and len(sys.argv)==3 and sys.argv[1]=="art-page":
    art_worker(sys.argv[2])
