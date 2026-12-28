"""Console-style management pages, scoped to the current local profile."""
import json, os, re, shutil, subprocess, time, uuid, urllib.request, urllib.parse, urllib.error
from pathlib import Path
import retrolinux_profiles as p
import retrolinux_import as imp
import retrolinux_r12 as r12

CONFIRM=[("cancel","Cancelar"),("yes","Confirmar")]
def encode(s):return urllib.parse.quote(str(s),safe="")
def decode(s):return urllib.parse.unquote(s)
def size(n):
    for unit in ("B","KiB","MiB","GiB","TiB"):
        if n<1024 or unit=="TiB":return f"{n:.1f} {unit}"
        n/=1024
def date(path):return time.strftime("%d/%m/%Y %H:%M",time.localtime(path.stat().st_mtime))
def secure(root,relative):
    root=Path(root)
    path=root/relative
    if root.is_symlink() or Path(relative).is_absolute() or ".." in Path(relative).parts:raise ValueError("Caminho inválido.")
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):raise ValueError("Arquivo indisponível.")
    if any(q.is_symlink() for q in path.parents if q!=root and q.is_relative_to(root)):raise ValueError("Caminho inválido.")
    return path
def game(key):
    system, sep, name=decode(key).partition(":")
    if not sep or system not in imp.CONSOLES:raise ValueError("Jogo inválido.")
    root=imp.root()/"Jogos"/system
    path=Path(name)
    if not path.is_relative_to(root):raise ValueError("Jogo fora da biblioteca.")
    return system,secure(root,path.relative_to(root))
def state_root():return p.data_root()/"States"
def saves_root():return p.data_root()/"Saves"
def save_path(page):
    folder,sep,relative=page.partition(":")[2].partition(":")
    if not sep or folder not in ("States","Saves"):raise ValueError("Save inválido.")
    path=secure(p.data_root()/folder,decode(relative))
    if path.suffix.lower()==".png":raise ValueError("Escolha o save correspondente.")
    return folder,path
def save_key(folder,path):return "save:"+folder+":"+encode(path.relative_to(p.data_root()/folder))
def bounded_files(root,limit=3000,seconds=1.0):
    end=time.monotonic()+seconds
    if not root.is_dir() or root.is_symlink():return
    seen=0
    for folder,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if not (Path(folder)/d).is_symlink()]
        for name in files:
            if seen>=limit or time.monotonic()>end:return
            seen+=1;f=Path(folder)/name
            if f.is_file() and not f.is_symlink():yield f
def selected_saves(key):
    _,g=game(key)
    # Restrict operations to canonical, profile-specific locations, even if a legacy cfg points elsewhere.
    pattern=re.compile(re.escape(g.stem)+r"(?i:\.state(?:\.auto|[0-9]+)?)")
    states=[f for f in bounded_files(state_root()) if pattern.fullmatch(f.name)]
    files=[f for f in bounded_files(saves_root()) if f.stem==g.stem]
    return [("States",f) for f in states]+[("Saves",f) for f in files]
def list_saves(row,key=None):
    files=selected_saves(key) if key else [(folder,f) for folder in ("States","Saves") for f in bounded_files(p.data_root()/folder) if f.suffix.lower()!=".png"]
    for folder,f in sorted(files,key=lambda x:x[1].stat().st_mtime,reverse=True)[:160]:
        row(save_key(folder,f),f.name,date(f),size(f.stat().st_size)+" • "+("Estado" if folder=="States" else "Save interno"),"page")
    if not files:row("","Nenhum save encontrado","","O jogo precisa salvar primeiro.")
def cfg_update(updates):
    path=p.retroarch_config()
    p.ensure_profile_config(p.active())
    lines=[line for line in p.read(path).splitlines() if line.partition("=")[0].strip() not in updates]
    p.atomic(path,"\n".join(lines)+"\n"+"".join(f'{k} = "{v}"\n' for k,v in updates.items()))
def account_status():return p.read(p.profile()/"ra-status","Não verificado")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def login_api(username,credential,token=False):
    fields={"r":"login","u":username,"t" if token else "p":credential}
    req=urllib.request.Request("https://retroachievements.org/dorequest.php",data=urllib.parse.urlencode(fields).encode(),headers={"User-Agent":"RetroLinux/0.1.12.5","Accept":"application/json"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as response:
        return json.loads(response.read(65536))
def verify_account(password=None,api=login_api):
    c=p.settings(p.retroarch_config());status=p.profile()/"ra-status"
    user=p.read(p.profile()/"ra-username",c.get("cheevos_username",""))
    credential=password if password is not None else c.get("cheevos_token","")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",user) or not credential:raise ValueError("Informe usuário e senha para conectar.")
    try:result=api(user,credential,password is None)
    except urllib.error.HTTPError as exc:
        if exc.code in (401,403):
            if password is None:cfg_update({"cheevos_enable":"false"})
            p.atomic(status,"Credenciais recusadas\n");return "Conta não autenticada."
        p.atomic(status,"Serviço indisponível\n");return "Falha ao consultar o serviço."
    except (OSError,ValueError,urllib.error.URLError):
        p.atomic(status,"Sem conexão — verificação indisponível\n");return "Não foi possível consultar o serviço."
    if not isinstance(result,dict) or result.get("Success") is not True:
        if password is None:cfg_update({"cheevos_enable":"false"});p.atomic(status,"Sessão não verificada\n")
        else:p.atomic(status,"Credenciais recusadas\n")
        return "Conta não autenticada. Confira as credenciais."
    token=result.get("Token");name=result.get("User",user)
    if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,256}",token) or not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name):
        p.atomic(status,"Resposta inválida\n");return "Resposta do serviço inválida."
    cfg_update({"cheevos_username":name,"cheevos_token":token,"cheevos_password":"","cheevos_enable":"true"})
    p.atomic(p.profile()/"ra-username",name+"\n");p.atomic(status,"Conta verificada em "+time.strftime("%d/%m %H:%M")+"\n")
    return "Conta conectada e conquistas ativadas."
def downloads(row):
    root=imp.downloads();root.mkdir(parents=True,exist_ok=True)
    row("refresh","Atualizar lista","Consultar","Downloads do navegador e do WebKit na pasta compartilhada.")
    row("import-games","Resolver importações",str(len(imp.pending(True)))+" pendente(s)","Escolher console ou importar arquivos autorizados.","launch")
    for record in sorted((p.base()/"download-progress").glob("*.json"),key=lambda f:f.stat().st_mtime,reverse=True)[:30]:
        try:
            d=json.loads(p.read(record));state=d["state"];age=time.time()-float(d["updated"])
            if age>86400:continue
            if state=="active" and age<15:
                try:os.kill(int(d["pid"]),0)
                except (OSError,ValueError):state="failed"
            elif state=="active":state="failed"
            if state=="active":row("","WebKit • "+d["name"],str(round(float(d["fraction"])*100))+"%","Download em andamento.")
            elif state=="failed":row("","WebKit • "+d["name"],"Interrompido","Tente novamente no aplicativo.")
        except (OSError,ValueError,KeyError,TypeError):continue
    for f in sorted(bounded_files(root,1000),key=lambda f:f.stat().st_mtime,reverse=True)[:150]:
        if f.name.endswith(".part"):state="Em andamento / incompleto"
        elif Path(str(f)+".part").exists():state="Aguardando conclusão"
        else:state="Arquivo disponível"
        row("download:"+encode(f.relative_to(root)),f.name,state,size(f.stat().st_size)+" • "+date(f),"page")
def apps():
    result=[]
    for line in p.read(p.base()/"apps.tsv").splitlines()[:100]:
        a=line.split("\t")
        if len(a)>=3:result.append([decode(a[0]),decode(a[1]),a[2] if a[2] in ("webkit","firefox") else "webkit",a[3] if len(a)>3 and a[3] in ("globe","game","trophy","folder") else "globe"])
    return result
def write_apps(a):
    path=p.base()/"apps.tsv";p.atomic(path,"".join("\t".join([encode(n),encode(u),e,i])+"\n" for n,u,e,i in a))
    from retrolinux_webapps import sync
    sync(path)
def app_index(page,items):
    idx=int(page[4:])
    if not 0<=idx<len(items):raise ValueError("Aplicativo indisponível.")
    return idx
def can_suspend():
    try:return subprocess.run(["busctl","call","org.freedesktop.login1","/org/freedesktop/login1","org.freedesktop.login1.Manager","CanSuspend"],capture_output=True,text=True,timeout=3).stdout.strip()=='s "yes"'
    except (OSError,subprocess.TimeoutExpired):return False
def handles(page):
    return page in ("downloads","storage","save-manager","controller-test","players","system-info","first-setup","retrolinux-achievements","ra-advanced","controller-calibration","advanced-settings") or page.startswith(("game:","game-saves:","save:","download:","app:","player:"))
def options(page,k):
    if k in ("delete-save","delete-download","delete-game","restore-state","remove-app","suspend","logout","clear-slot","clear-app-data"):return CONFIRM
    if k=="swap-slot":return [(str(i),"Player "+str(i+1)) for i in range(1,4) if i!=int(page[7:])]
    if k=="deadzone":return [(str(n),str(n)+"% da amplitude") for n in (20,30,40,50,60,70)]
    if k=="engine":return [("webkit","WebKit"),("firefox","Firefox")]
    if k=="app-icon":return [(s,l) for s,l in (("globe","Internet"),("game","Jogos"),("trophy","Conquistas"),("folder","Arquivos"))]
    if k=="move-app":return [("up","Mover para antes"),("down","Mover para depois")]
    if k=="associate":
        slot=int(page[7:]);occupied={v for i,v in enumerate(r12.slot_profiles()) if i!=slot}
        return [(pid,p.read(p.profile(pid)/"name","Jogador")) for pid in ["default"]+[f.name for f in sorted((p.base()/"profiles").glob("*")) if f.name!="default" and p.valid(f.name) and (f/"name").is_file()] if pid not in occupied and not p.is_guest(pid)]
    if k=="hardcore":return [("true","Ativado"),("false","Desativado")]
    return None
def rows(page,row):
    if page in ("retrolinux-achievements","ra-advanced") and p.is_guest():
        row("","Visitante temporário","","Entre com um perfil local para vincular conquistas.");return
    if page=="retrolinux-achievements":
        c=p.settings(p.retroarch_config())
        row("","Estado da conta",account_status(),"Verificação real no serviço. A informação corresponde à última tentativa.")
        row("","Conquistas no emulador","Ativadas" if c.get("cheevos_enable")=="true" else "Desativadas","A conta ainda pode exigir um núcleo e um jogo compatíveis.")
        row("username","Usuário",p.read(p.profile()/"ra-username",c.get("cheevos_username","Não informado")),"Primeiro informe seu usuário.","text")
        row("connect","Conectar conta","Informe a senha","Valida a conta, ativa conquistas e guarda somente o token local.","secret")
        if c.get("cheevos_token"):
            row("verify","Verificar conexão","Consultar","Verifica o token atual sem pedir a senha.")
            row("hardcore","Modo Hardcore",c.get("cheevos_hardcore_mode_enable","false"),"Desativa retomada por estado.","choice")
            row("logout","Desconectar","Confirmar","Remove as credenciais deste perfil.","choice")
        row("ra-advanced","Estatísticas avançadas","Abrir","Chave Web API opcional para sincronizar estatísticas.","page")
    elif page=="ra-advanced":
        row("ra-web-key","Chave Web API","Configurada" if p.read(p.profile()/"ra-web-key") else "Não configurada","Opcional; não é a senha da conta.","secret")
        row("ra-sync","Sincronizar estatísticas","Atualizar","Consulta progresso real da conta.")
    elif page=="downloads":downloads(row)
    elif page.startswith("download:"):
        f=secure(imp.downloads(),decode(page[9:]));partial=f.name.endswith(".part") or Path(str(f)+".part").exists()
        row("",f.name,size(f.stat().st_size),date(f))
        if not partial and f.suffix.lower() in imp.FORMATS|imp.ARCHIVES:row("import-download","Importar jogo","Verificar","Usa o importador seguro e mantém o original.")
        row("import-games","Importações pendentes","Abrir","Escolha manual de console.","launch")
        if not partial:row("delete-download","Excluir arquivo","Confirmar","Exclui somente este download, não o jogo importado.","choice")
    elif page=="storage":
        d=shutil.disk_usage(imp.root() if imp.root().exists() else Path.home())
        row("","Espaço livre",size(d.free),"Total: "+size(d.total)+" • Usado: "+size(d.used))
        for folder,label,key in (("Jogos","Jogos",""),("Downloads","Downloads","downloads"),("States","Estados","save-manager"),("Saves","Saves","save-manager"),("Perfis","Dados de outros perfis",""),("BIOS","BIOS","")):
            n=sum(f.stat().st_size for f in bounded_files(imp.root()/folder,5000,0.25))
            row(key,label,size(n),"Estimativa limitada; não faz varredura durante jogos.","page" if key else "")
        row("save-manager","Saves do perfil atual","Abrir","Gerencie somente os dados deste perfil.","page")
    elif page=="save-manager":list_saves(row)
    elif page.startswith("game-saves:"):list_saves(row,page[11:])
    elif page.startswith("save:"):
        folder,f=save_path(page)
        row("",f.name,date(f),size(f.stat().st_size)+" • "+folder)
        if Path(str(f)+".png").is_file() and not Path(str(f)+".png").is_symlink():row("","Captura do estado","Disponível","Imagem associada ao estado.")
        row("export-save","Exportar cópia","Downloads","Copia o arquivo e sua captura, se existir.")
        if folder=="States" and not f.name.endswith(".state.auto"):row("restore-state","Usar na próxima retomada","Confirmar","Copia para o estado automático, preservando o anterior em backup.","choice")
        row("delete-save","Excluir save","Confirmar","Remove somente este arquivo e a captura correspondente.","choice")
    elif page.startswith("game:"):
        key=page[5:];system,f=game(key)
        row("play-game","Jogar",f.stem,"Inicia sem carregar estado automático.","launch")
        if system not in ("PS2","PS3","Xbox360"):
            c=p.settings(p.retroarch_config());auto=any(x.name.endswith(".state.auto") for folder,x in selected_saves(key) if folder=="States")
            if auto and not (c.get("cheevos_enable")==c.get("cheevos_hardcore_mode_enable")=="true"):row("resume-game","Retomar jogo","Estado automático","Carrega a retomada existente; depende do núcleo.","launch")
        fav=key in p.read(p.profile()/"favorites").splitlines()
        row("favorite-game","Favorito","Remover" if fav else "Adicionar","Preferência deste perfil.")
        h=p.history().get(key,(0,0,0,"",""));row("","Estatísticas",f"{h[1]//60} min • {h[2]} sessões","Tempo observado e sessões deste perfil.")
        row("retrolinux-achievements","Conquistas","Conta","RetroAchievements do perfil ativo.","page")
        row("game-saves:"+key,"Gerenciar saves","Abrir","Estados e saves internos deste jogo.","page")
        if system not in ("PS2","PS3","Xbox360"):
            import retrolinux_performance as perf
            g=perf.game_options(key)
            row("game-performance","Desempenho",g.get("performance","inherit"),"Perfil exclusivo deste jogo.","choice")
            row("game-resolution","Resolução",g.get("display","inherit"),"Escala exclusiva deste jogo.","choice")
        if f.suffix.lower() not in (".cue",".m3u",".ccd",".bin",".elf",".self",".xex"):row("delete-game","Remover jogo","Confirmar","Remove apenas o arquivo selecionado da biblioteca compartilhada; saves permanecem.","choice")
    elif page.startswith("app:"):
        items=apps();i=app_index(page,items);n,u,e,icon=items[i]
        row("app-name","Nome",n,"Altere o nome do bloco.","text");row("app-url","Endereço",u,"HTTP ou HTTPS.","text");row("engine","Motor",e,"Escolha o navegador isolado.","choice");row("app-icon","Imagem",icon,"Escolha um ícone integrado.","choice");row("move-app","Ordenar","Selecionar posição","Move o bloco entre aplicativos personalizados.","choice");row("clear-app-data","Limpar dados deste app","Confirmar","Apaga cookies, cache e sessão apenas deste aplicativo.","choice");row("remove-app","Remover bloco","Confirmar","Remove o atalho; não apaga cookies ou sessões.","choice")
    elif page=="players":
        for i,v in enumerate(r12.slot_profiles()):
            row("player:"+str(i),"Player "+str(i+1),p.read(p.profile(v)/"name","Jogador") if v else "Visitante / sem perfil","Perfil local associado ao jogador.","page")
        row("controller-test","Testar controles","Abrir","Exibe botões e eixos SDL.","page")
    elif page.startswith("player:"):
        i=int(page[7:]);v=r12.slot_profiles()[i]
        row("","Player "+str(i+1),p.read(p.profile(v)/"name","Jogador") if v else "Visitante","Perfis não podem ocupar duas posições.")
        if v:
            from retrolinux_participation import summary
            count,seconds=summary(v);row("","Participação em multiplayer",f"{count} sessão(ões) • {seconds//60} min","Participação local registrada; não equivale a conquistas online.")
        if i==0:row("profiles","Selecionar perfil","Abrir","Perfil principal e dono dos saves.","launch")
        else:row("associate","Associar perfil","Selecionar","Escolha um perfil não ocupado.","choice");row("clear-slot","Usar visitante","Confirmar","Sem dados permanentes neste jogador.","choice");row("swap-slot","Trocar associação","Selecionar","Troca perfis entre P2, P3 e P4; não altera as portas físicas do emulador.","choice")
    elif page=="controller-calibration":
        row("deadzone","Sensibilidade do analógico",p.read(p.base()/"controller-deadzone","60"),"Ajuste a zona de ativação e teste o controle. Não altera os botões físicos.","choice")
        row("controller-test","Testar controle","Abrir","Visualize os eixos em tempo real.","page")
    elif page=="controller-test":
        row("","Teste do controle","Ao vivo","Pressione botões e mova os eixos. Segure B por 1 s ou use Esc para voltar.")
        for f in sorted(Path("/sys/class/input").glob("js*"))[:8]:row("",p.read(f/"device/name",f.name),f.name,"Dispositivo detectado.")
    elif page=="advanced-settings":
        for key,label,detail in (("retrolinux-performance","Desempenho avançado","Renderizador, GameMode e calibração."),("retrolinux-emulators","Núcleos de emulação","Alternativos de compatibilidade."),("game-bios","BIOS","Firmware local."),("retrolinux-emulators --menu","Mapeamento RetroArch","Ajustes específicos do controle."),("retrolinux-hardware","Hardware e drivers","Informações técnicas.")):
            row(key,label,"Abrir",detail,"page")
    elif page=="system-info":
        row("","RetroLinux","R12.5","Sistema de jogos para PCs.")
        row("","Kernel",os.uname().release,os.uname().machine)
        row("retrolinux-hardware","Hardware e drivers","Abrir","Informações detalhadas.","page")
        row("storage","Armazenamento","Abrir","Espaço utilizado e disponível.","page")
        supported=can_suspend()
        row("suspend" if supported else "","Suspender","Confirmar" if supported else "Indisponível","Somente se o hardware e o sistema suportarem.","choice" if supported else "")
    elif page=="first-setup":
        row("","Configuração inicial","Concluída" if p.read(p.base()/"setup-completed")=="true" else "Opcional","A interface sempre inicia diretamente; você pode configurar depois.")
        for key,label in (("profiles","Criar ou selecionar perfil"),("nm-connection-editor","Conectar à rede"),("arandr","Configurar tela"),("players","Associar controles"),("retrolinux-achievements","Conectar conquistas")):row(key,label,"Opcional","Pode ser alterado depois.","launch" if key=="profiles" else "page")
        row("setup-done","Concluir","Marcar como concluído","A configuração inicial é opcional.")
def act(page,k,v):
    if page in ("retrolinux-achievements","ra-advanced") and p.is_guest():raise ValueError("Entre com um perfil local para vincular conquistas.")
    if k in ("refresh",):return ""
    if k in ("delete-save","delete-download","delete-game","restore-state","remove-app","suspend","logout","clear-slot","clear-app-data"):
        if v=="cancel":return "Cancelado."
        if v!="yes":raise ValueError("Confirmação necessária.")
        from retrolinux_performance import game_active
        if game_active():raise ValueError("Encerre o jogo antes de alterar estes dados.")
    if page=="retrolinux-achievements":
        if k=="username":
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",v.strip()):raise ValueError("Usuário inválido.")
            existing=p.settings(p.retroarch_config()).get("cheevos_username","")
            if existing and existing.casefold()!=v.strip().casefold():
                cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_token":"","cheevos_password":""})
                (p.profile()/"ra-stats.tsv").unlink(missing_ok=True)
                (p.profile()/"ra-web-key").unlink(missing_ok=True)
            p.atomic(p.profile()/"ra-username",v.strip()+"\n");p.atomic(p.profile()/"ra-status","Aguardando autenticação\n");return "Agora selecione Conectar conta."
        if k=="connect":return verify_account(v)
        if k=="verify":return verify_account()
        if k=="hardcore" and v in ("true","false"):cfg_update({"cheevos_hardcore_mode_enable":v});return "Preferência salva."
        if k=="logout":
            cfg_update({"cheevos_enable":"false","cheevos_username":"","cheevos_password":"","cheevos_token":"","cheevos_hardcore_mode_enable":"false"})
            for f in ("ra-web-key","ra-stats.tsv","ra-status","ra-username"):(p.profile()/f).unlink(missing_ok=True)
            return "Conta desconectada."
    if page=="ra-advanced":
        if k=="ra-web-key":
            if v and not re.fullmatch(r"[A-Za-z0-9_-]{8,128}",v.strip()):raise ValueError("Chave inválida.")
            p.atomic(p.profile()/"ra-web-key",v.strip()+"\n");return "Chave salva."
        if k=="ra-sync":
            from retrolinux_stats import sync
            sync();return "Sincronização concluída."
    if page.startswith("download:"):
        f=secure(imp.downloads(),decode(page[9:]))
        if f.name.endswith(".part") or Path(str(f)+".part").exists():raise ValueError("Download ainda incompleto.")
        if k=="import-download":
            if f.suffix.lower() not in imp.FORMATS|imp.ARCHIVES:raise ValueError("Formato não suportado.")
            subprocess.Popen([str(Path(__file__).with_name("retrolinux-import")),"--prepare",str(f)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);return "Verificação iniciada."
        if k=="delete-download":f.unlink();return "Download excluído."
    if page.startswith("save:"):
        folder,f=save_path(page);png=Path(str(f)+".png")
        if k=="export-save":
            dest=imp.downloads()/("Save-"+uuid.uuid4().hex[:8]);dest.mkdir(parents=True)
            shutil.copy2(f,dest/f.name)
            if png.is_file() and not png.is_symlink():shutil.copy2(png,dest/png.name)
            return "Exportado em "+dest.name
        if k=="delete-save":
            f.unlink();png.unlink(missing_ok=True);return "Save excluído."
        if k=="restore-state" and folder=="States":
            m=re.fullmatch(r"(.+)\.state(?:\.auto|[0-9]+)?",f.name)
            if not m:raise ValueError("Estado inválido.")
            target=f.with_name(m[1]+".state.auto")
            if target==f:return "Já é o estado automático."
            if target.is_symlink():raise ValueError("Estado de destino inválido.")
            if target.exists():
                backup=imp.downloads()/("Backup-save-"+uuid.uuid4().hex[:8]);backup.mkdir(parents=True);shutil.copy2(target,backup/target.name)
                oldpng=Path(str(target)+".png")
                if oldpng.is_file() and not oldpng.is_symlink():shutil.copy2(oldpng,backup/oldpng.name)
            if target.is_symlink():raise ValueError("Estado de destino inválido.")
            tmp=target.with_name(target.name+"."+uuid.uuid4().hex+".tmp");shutil.copy2(f,tmp);os.replace(tmp,target)
            targetpng=Path(str(target)+".png");targetpng.unlink(missing_ok=True)
            if png.is_file() and not png.is_symlink():shutil.copy2(png,targetpng)
            return "Estado automático preparado."
    if page.startswith("game:"):
        key=page[5:];system,f=game(key)
        if k=="favorite-game":
            path=p.profile()/"favorites";fav=set(p.read(path).splitlines());fav.symmetric_difference_update({key});p.atomic(path,"\n".join(sorted(fav))+"\n");return "Favoritos atualizados."
        if k=="delete-game":
            if f.suffix.lower() in (".cue",".m3u",".ccd",".bin",".elf",".self",".xex"):raise ValueError("Use o gerenciador de arquivos para jogos com múltiplos arquivos.")
            f.unlink();imp.notice("Jogo removido da biblioteca.",True);return "Jogo removido; saves preservados."
    if page.startswith("app:"):
        a=apps();i=app_index(page,a)
        if k=="app-name":
            if not v.strip() or len(v)>80:raise ValueError("Nome inválido.")
            a[i][0]=v.strip()
        elif k=="app-url":
            u=urllib.parse.urlsplit(v.strip())
            if u.scheme not in ("http","https") or not u.hostname or u.username or u.password:raise ValueError("Endereço inválido.")
            a[i][1]=v.strip()
        elif k=="engine":a[i][2]=v
        elif k=="app-icon":a[i][3]=v
        elif k=="move-app":
            j=max(0,min(len(a)-1,i+(-1 if v=="up" else 1)));a[i],a[j]=a[j],a[i]
        elif k=="clear-app-data":
            from retrolinux_webapps import app_dir,root
            n,u,e,_=a[i];target=app_dir(e,u,n)
            if target.is_symlink() or not target.resolve().is_relative_to(root().resolve()):raise ValueError("Caminho de dados inválido.")
            if target.exists():shutil.rmtree(target)
        elif k=="remove-app":a.pop(i)
        else:raise ValueError("Ação inválida.")
        write_apps(a);return "Aplicativos atualizados."
    if page.startswith("player:"):
        i=int(page[7:])
        if k=="associate":r12.assign_profile(i,v);return "Perfil associado."
        if k=="clear-slot":r12.assign_profile(i,"");return "Visitante selecionado."
        if k=="swap-slot":
            j=int(v)
            if not 1<=i<4 or not 1<=j<4 or i==j:raise ValueError("Posição inválida.")
            slots=r12.slot_profiles();slots[i],slots[j]=slots[j],slots[i];p.atomic(p.base()/"player-profiles","\n".join(slots)+"\n");return "Associação trocada."
    if page=="controller-calibration" and k=="deadzone":
        if v not in dict(options(page,k)):raise ValueError("Zona inválida.")
        p.atomic(p.base()/"controller-deadzone",v+"\n");cfg_update({"input_axis_threshold":str(int(v)/100)})
        return "Sensibilidade ajustada."
    if page=="system-info" and k=="suspend":
        if not can_suspend():raise ValueError("Suspensão indisponível.")
        subprocess.run(["systemctl","suspend"],check=True,timeout=15);return "Suspensão solicitada."
    if page=="first-setup" and k=="setup-done":p.atomic(p.base()/"setup-completed","true\n");return "Configuração inicial concluída."
    raise ValueError("Ação não disponível.")
