"""Profile-scoped RetroAchievements UI and bounded, on-demand account history."""
import json,re,time,urllib.parse,urllib.request
import retrolinux_profiles as p
import retrolinux_r125 as old
from retrolinux_stats import NoRedirect

def route(page):
    parts=page.split(":")
    if parts[0]=="ra-game" and len(parts)==3:
        pid=parts[1];gid=int(parts[2])
    else:
        pid=parts[1] if len(parts)==2 else p.active();gid=None
    if not p.valid(pid) or (pid!="default" and not (p.profile(pid)/"name").is_file()):raise ValueError("Perfil indisponível.")
    return parts[0],pid,gid

def key(pid):return p.read(p.profile(pid)/"ra-web-key")
def cfg(pid):return p.settings(p.retroarch_config(pid))
def get(pid,endpoint,**args):
    user=cfg(pid).get("cheevos_username","");api_key=key(pid)
    if not user or not api_key:raise ValueError("Conecte a conta e configure a chave Web API em Opções da conta.")
    try:
        req=urllib.request.Request("https://retroachievements.org/API/"+endpoint+".php?"+urllib.parse.urlencode({"u":user,"y":api_key,**args}),headers={"User-Agent":"RetroLinux/R12.6"})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=8) as r:return json.loads(r.read(2*1024*1024))
    except Exception:raise ValueError("RetroAchievements indisponível ou chave Web API inválida.") from None

def cached(pid,name):
    try:
        d=json.loads(p.read(p.profile(pid)/name))
        return d if d.get("account")==cfg(pid).get("cheevos_username") else {}
    except (ValueError,TypeError,AttributeError):return {}
def cache(pid,name,items):
    p.atomic(p.profile(pid)/name,json.dumps({"account":cfg(pid).get("cheevos_username"),"date":time.strftime("%d/%m %H:%M"),"items":items},ensure_ascii=False))
def games(pid,fetch=get):
    # bounded first 500 most recently unlocked titles; no request during gameplay
    rows=fetch(pid,"API_GetUserCompletionProgress",c=500,o=0)["Results"]
    if not isinstance(rows,list):raise ValueError("Resposta inválida.")
    result=[]
    for g in rows[:500]:
        result.append(dict(id=int(g["GameID"]),name=str(g["Title"])[:160],earned=max(int(g["NumAwarded"]),int(g["NumAwardedHardcore"])),total=int(g["MaxPossible"])))
    cache(pid,"ra-games.json",result);return result
def detail(pid,gid,fetch=get):
    if gid<=0:raise ValueError("Jogo inválido.")
    d=fetch(pid,"API_GetGameInfoAndUserProgress",g=gid)
    result=[]
    for x in d["Achievements"].values():
        earned=x.get("DateEarnedHardcore") or x.get("DateEarned")
        result.append(dict(name=str(x["Title"])[:160],desc=str(x.get("Description",""))[:400],points=int(x.get("Points",0)),earned=str(earned or "")[:48],hardcore=bool(x.get("DateEarnedHardcore"))))
    cache(pid,f"ra-game-{gid}.json",result[:1000]);return result
def rows(page,row):
    kind,pid,gid=route(page)
    if p.is_guest(pid):row("","Visitante","","Use um perfil local para vincular conquistas.");return
    c=cfg(pid)
    if kind in ("retrolinux-achievements","ra"):
        row("username","Usuário",p.read(p.profile(pid)/"ra-username",c.get("cheevos_username","Não informado")),"Conta RetroAchievements.","text")
        status=old.account_status(pid)
        connected=c.get("cheevos_enable")=="true" and bool(c.get("cheevos_token"))
        shown="Conectado" if connected and status.startswith("Conta verificada") else "Não verificado" if connected else "Conectar"
        row("connect","Senha",shown,status+". Digite a senha para autenticar; ela não será armazenada.","secret")
        row("hardcore","Hardcore",c.get("cheevos_hardcore_mode_enable","false"),"Desativa estados de retomada e trapaças nos jogos compatíveis.","choice")
        row("ra-games:"+pid,"Conquistas","Ver conquistas","Consulte jogos e conquistas desbloqueadas ou bloqueadas.","page")
    elif kind=="ra-games":
        if key(pid):row("refresh-games","Atualizar conquistas","Consultar","Consulta o progresso da conta.")
        else:row("ra-advanced:"+pid,"Configurar consulta","Abrir","A API de consulta exige uma chave Web API separada da senha.","page")
        d=cached(pid,"ra-games.json")
        for g in d.get("items",[])[:150]:row(f'ra-game:{pid}:{g["id"]}',g["name"],f'{g["earned"]}/{g["total"]}',"Abrir lista de conquistas.","page")
        if not d.get("items"):row("","Nenhum jogo consultado","","Atualize para obter o progresso real, ou consulte seu perfil no site.")
        row("ra-web","Abrir RetroAchievements","Site oficial","Consulte suas conquistas na sua conta pelo navegador.","launch")
        if key(pid):row("ra-advanced:"+pid,"Opções da conta","Abrir","Verificar, desconectar ou alterar chave da consulta.","page")
    elif kind=="ra-game":
        row("refresh-game","Atualizar conquistas","Consultar","Consulta conquistas deste jogo.")
        d=cached(pid,f"ra-game-{gid}.json")
        for a in d.get("items",[])[:150]:
            row("",a["name"],("Desbloqueada • " if a["earned"] else "Bloqueada • ")+str(a["points"])+" pts",a["desc"]+(" • "+a["earned"] if a["earned"] else "")+(" • Hardcore" if a["hardcore"] else ""))
        if not d.get("items"):row("","Nenhuma conquista consultada","","Selecione atualizar.")
    elif kind=="ra-advanced":
        row("verify","Verificar conexão","Consultar",old.account_status(pid))
        row("logout","Desconectar","Confirmar","Remove apenas a conta deste perfil.","choice")
        row("ra-web-key","Chave Web API","Configurada" if key(pid) else "Não configurada","Obtenha a chave nas configurações da conta no site oficial.","secret")
        row("ra-sync","Sincronizar estatísticas","Atualizar","Consulta resultados reais.")
def act(page,k,v):
    kind,pid,gid=route(page)
    if p.is_guest(pid):raise ValueError("Use um perfil local.")
    if k=="refresh":return ""
    if k=="username":
        name=v.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name):raise ValueError("Usuário inválido.")
        existing=cfg(pid).get("cheevos_username","")
        if existing.casefold()!=name.casefold():
            old.cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_token":"","cheevos_password":""},pid)
            clear(pid)
        p.atomic(p.profile(pid)/"ra-username",name+"\n")
        if existing.casefold()!=name.casefold() or not cfg(pid).get("cheevos_token"):p.atomic(p.profile(pid)/"ra-status","Aguardando senha\n")
        return "Selecione Senha para conectar."
    if k=="connect":return old.verify_account(v,pid=pid)
    if k=="verify":return old.verify_account(pid=pid)
    if k=="hardcore" and v in ("true","false"):old.cfg_update({"cheevos_hardcore_mode_enable":v},pid);return "Preferência salva."
    if k=="logout" and v=="yes":
        old.cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_password":"","cheevos_token":"","cheevos_hardcore_mode_enable":"false"},pid);clear(pid);(p.profile(pid)/"ra-username").unlink(missing_ok=True);(p.profile(pid)/"ra-status").unlink(missing_ok=True);return "Conta desconectada."
    if k=="logout" and v=="cancel":return "Cancelado."
    if k=="ra-web-key":
        if v and not re.fullmatch(r"[A-Za-z0-9_-]{8,128}",v.strip()):raise ValueError("Chave inválida.")
        p.atomic(p.profile(pid)/"ra-web-key",v.strip()+"\n");return "Chave salva."
    if k=="ra-sync":
        from retrolinux_stats import sync
        sync(pid);return "Estatísticas atualizadas."
    if k=="refresh-games":games(pid);return "Conquistas atualizadas."
    if k=="refresh-game" and gid is not None:detail(pid,gid);return "Conquistas atualizadas."
    raise ValueError("Ação indisponível.")
def clear(pid):
    for path in [p.profile(pid)/n for n in ("ra-web-key","ra-stats.tsv","ra-games.json")]+list(p.profile(pid).glob("ra-game-*.json")):path.unlink(missing_ok=True)
