"""R13.6: native settings, read-only hardware inventory and safe factory reset."""
import json, os, re, shutil, subprocess
from pathlib import Path
import retrolinux_profiles as p
import retrolinux_performance as perf
import retrolinux_r12 as r12

CONSOLES={"NES":"Nintendinho","MegaDrive":"Mega Drive","SNES":"Super Nintendo","PS1":"PlayStation","MasterSystem":"Master System","N64":"Nintendo 64","Saturn":"Saturn","PS2":"PlayStation 2","PS3":"PlayStation 3","Xbox360":"Xbox 360"}
MODERN={"PS2","PS3","Xbox360"}
YES=[("true","Sim"),("false","Não")]
CONFIRM=[("cancel","Não"),("yes","Sim")]
HUD_FIELDS={
 "hud-enabled":("Exibir medidor de FPS","false","Mostra as métricas durante a execução dos jogos."),
 "hud-fps":("FPS","true","Cadência medida pelo núcleo Libretro; não equivale necessariamente a quadros apresentados."),
 "hud-frame":("Tempo de quadro","true","Tempo médio entre chamadas do núcleo, em milissegundos."),
 "hud-cpu":("Uso da CPU","true","Utilização total do processador."),
 "hud-gpu":("Uso da GPU","true","Utilização da GPU quando o driver disponibiliza a informação."),
 "hud-ram":("Memória RAM","true","Memória física utilizada pelo sistema."),
 "hud-vram":("Memória de vídeo","false","Uso de VRAM quando o driver disponibiliza a informação."),
 "hud-cpu-temp":("Temperatura da CPU","false","Temperatura quando existe sensor compatível."),
 "hud-gpu-temp":("Temperatura da GPU","false","Temperatura quando existe sensor compatível."),
 "hud-graph":("Gráfico de tempo de quadro","false","Histórico dos intervalos médios medidos."),
}
POSITIONS={"tl":"Superior esquerdo","tr":"Superior direito","bl":"Inferior esquerdo","br":"Inferior direito"}
def yes(v):return "Sim" if v else "Não"
def pref(k,d="false"):return p.read(p.base()/k,d)
def save(k,v):p.atomic(p.base()/k,v+"\n")
def hardware_rows(row,run):
    def emit(label,value,detail="Componente detectado.",group="hw"):
        if value:row("",label,str(value),detail,"item-"+group)
    row("group:hw","Hardware","","Componentes físicos e informações do sistema.","group")
    try: cpu=json.loads(run("env","LC_ALL=C","lscpu","-J",timeout=4)); cpu={x["field"].rstrip(":"):x["data"] for x in cpu.get("lscpu",[])}
    except Exception:cpu={}
    model=cpu.get("Model name") or next((x.split(":",1)[1].strip() for x in p.read(Path("/proc/cpuinfo")).splitlines() if x.startswith("model name")),"Não informado")
    emit("Processador",model)
    emit("Núcleos / threads",str(cpu.get("Core(s) per socket") or "—")+" por soquete / "+str(os.cpu_count() or 0))
    emit("Arquitetura",os.uname().machine)
    emit("Frequência máxima",cpu.get("CPU max MHz","Não informado")+" MHz" if cpu.get("CPU max MHz") else "Não informado")
    emit("Memória RAM",f"{perf.memory_mib()/1024:.2f} GiB")
    emit("Kernel",os.uname().release)
    for name,file in (("Placa-mãe","board_name"),("Fabricante","board_vendor"),("Modelo do computador","product_name"),("BIOS","bios_version")):
        emit(name,p.read(Path("/sys/class/dmi/id")/file,"Não informado"))
    emit("Firmware","UEFI" if Path("/sys/firmware/efi").exists() else "BIOS/Legacy")
    try:
        for b in json.loads(run("lsblk","-J","-d","-o","NAME,MODEL,SIZE,TYPE",timeout=4)).get("blockdevices",[]):
            if b.get("type")=="disk":emit("Armazenamento",f"{(b.get('model') or b['name']).strip()} · {b.get('size','')}")
    except Exception:pass
    pci=[]
    try:
        for block in run("env","LC_ALL=C","lspci","-nnk",timeout=4).splitlines():
            if block and not block[0].isspace():
                desc=re.sub(r"^\S+\s+","",block);cls,_,name=desc.partition(": ")
                label=next((v for k,v in (("VGA","Vídeo"),("3D","Vídeo"),("Audio","Áudio"),("Ethernet","Rede Ethernet"),("Network","Wi-Fi / rede"),("USB","Controlador USB"),("SATA","Armazenamento"),("Non-Volatile","Armazenamento"),("Bluetooth","Bluetooth")) if k.lower() in cls.lower()),cls)
                pci.append([label,name or desc,"Não identificado"])
            elif pci and "Kernel driver in use:" in block:pci[-1][2]=block.split("Kernel driver in use:",1)[1].strip()
    except Exception:pass
    for label,name,driver in pci:emit(label,name)
    touch=[]
    for d in sorted(Path("/sys/class/input").glob("event*")):
        name=p.read(d/"device/name")
        if not name:continue
        if re.search(r"touchpad|synaptics|elan|alps",name,re.I):label="Touchpad"
        elif re.search(r"gamepad|joystick|controller|xbox",name,re.I):label="Controle USB"
        else:continue
        driver="Não identificado"
        for ancestor in [d.resolve(),*d.resolve().parents]:
            if (ancestor/"driver").is_symlink():driver=(ancestor/"driver").resolve().name;break
        touch.append((label,name,driver))
        emit(label,name)
    row("group:sw","Software e drivers","","Drivers associados aos dispositivos detectados.","group")
    for label,name,driver in pci+touch:emit(label,driver,name,"sw")
    if not any(x[0]=="Touchpad" for x in touch):emit("Touchpad","Não detectado","Nenhum touchpad identificado.","sw")
    for dev in sorted(Path("/sys/bus/usb/devices").glob("*:*"))[:48]:
        if (dev/"driver").is_symlink():
            name=p.read(dev.parent/"product") or p.read(Path("/sys/bus/usb/devices")/dev.name.split(":")[0]/"product") or dev.name
            emit("Dispositivo USB",(dev/"driver").resolve().name,name,"sw")
    for i in sorted(Path("/sys/class/net").glob("*")):
        if i.name!="lo" and (i/"device/driver").is_symlink():emit("Wi-Fi" if (i/"wireless").exists() else "Rede", (i/"device/driver").resolve().name,i.name,"sw")

def sinks(run):
    active=run("pactl","get-default-sink")
    try:
        data=json.loads(run("pactl","-f","json","list","sinks",timeout=5))
        out=[(x["name"],x.get("description") or x["name"]) for x in data]
    except Exception:
        out=[(a[1],a[1]) for line in run("pactl","list","short","sinks").splitlines() if len(a:=line.split())>1]
    return active,out

def rows(page,row,run,time_status):
    if page=="system-info":
        row("","Versão do sistema","R13.6","Versão instalada do RetroLinux.","info")
        row("","Kernel",os.uname().release,os.uname().machine,"info")
        row("retrolinux-hardware","Hardware e drivers","","Informações detalhadas.","page")
        row("storage","Armazenamento","","Espaço utilizado e disponível.","page")
    elif page=="advanced-settings":
        row("retrolinux-emulators --menu","Mapeamento RetroArch","","Ajustes específicos do controle.","page")
        row("suspend-enabled","Habilitar suspensão",yes(pref("suspend-enabled")=="true"),"Exibe Suspender no menu de energia quando o hardware oferece suporte.","choice")
        row("battery-visible","Exibir % da bateria",yes(pref("battery-visible")=="true"),"Mostra a carga à esquerda do relógio; nível indisponível aparece como 0%.","choice")
        row("terminal-enabled","Habilitar terminal",yes(pref("terminal-enabled")=="true"),"Para acessar o terminal, pressione Ctrl+Alt+T.","choice")
        row("factory-reset","Resetar o sistema","","Apaga os dados locais do RetroLinux. Esta ação não pode ser desfeita.","confirm")
    elif page=="retrolinux-hardware":hardware_rows(row,run)
    elif page=="system-general":
        kb=pref("keyboard-layout","br");lang=pref("language",os.environ.get("LANG","pt_BR.UTF-8"))
        from retrolinux_categories import regional_options
        row("keyboard-layout","Teclado",dict(regional_options("keyboard-layout")).get(kb,kb),"Layout aplicado à sessão e lembrado após reiniciar.","choice")
        row("language","Idioma",lang,"Idioma dos aplicativos na próxima sessão. A interface mantém português.","choice")
        try:
            t=time_status();row("timezone","Fuso horário",t.get("Timezone","Indisponível"),"Fuso horário local.","choice")
            can=t.get("CanNTP")=="yes";enabled=t.get("NTP")=="yes"
            row("ntp" if can else "","Horário automático",yes(enabled) if can else "Indisponível","Sincroniza pela rede. Estado: "+("sincronizado" if t.get("NTPSynchronized")=="yes" else "aguardando rede/servidor" if enabled else "desativado")+".","choice" if can else "info")
        except (OSError,RuntimeError):row("","Horário automático","Indisponível","Serviço de horário não acessível.","info")
    elif page=="retrolinux-performance":
        row("performance","Perfil de desempenho",perf.MODES[perf.selected()],"Define como os emuladores usam os recursos. Automático considera CPU, RAM e benchmark disponível. Hardware antigo reduz filtros e efeitos para melhorar a fluidez.","choice")
        row("menu-renderer","Renderizador do menu",pref("menu-renderer","software"),"Software usa a CPU; Acelerado usa a GPU. Aplicado na próxima sessão.","choice")
        row("game-mode","GameMode",yes(pref("game-mode")=="true"),"Prioriza jogos temporariamente, quando disponível, sem overclock.","choice")
        row("calibrate","Recalibrar hardware","","Retorna o perfil para Automático e o renderizador para Software.","confirm")
    elif page=="arandr":
        try:ds=r12.displays()
        except Exception:ds=[]
        if not ds:row("","Vídeo indisponível","","Nenhuma sessão gráfica detectada.","info");return True
        primary=next((d for d in ds if d["primary"]),next((d for d in ds if d["current"]),ds[0]))
        active=[i for i,d in enumerate(ds) if d["current"]]
        mode="Somente tela 1" if active==[0] else "Somente tela 2" if active==[1] else ("Espelhar" if len({(ds[i]["x"],ds[i]["y"]) for i in active})==1 else "Estender") if len(active)>1 else "Nenhuma tela ativa"
        row("screen-mode","Resolução",primary["current"],"Resolução em uso no monitor principal. Confirme em até 10 segundos.","choice")
        row("display-layout","Modo de exibição",mode,"Somente tela 1, somente tela 2, espelhar ou estender.","choice")
        row("display-primary","Monitor principal",primary["name"],"Selecione uma tela ativa.","choice")
        row("display-rate","Taxa de atualização",str(primary.get("rate","—"))+" Hz","Escolha uma frequência suportada.","choice")
        row("display-rotation","Orientação",primary["rotation"],"Rotação do monitor principal.","choice")
    elif page=="pavucontrol":
        try:
            volume=run("pactl","get-sink-volume","@DEFAULT_SINK@").split("/")[1].strip()
            mute=run("pactl","get-sink-mute","@DEFAULT_SINK@").split(":")[-1].strip()
            active,out=sinks(run)
            row("volume","Volume",volume,"Arraste o controle ou use esquerda e direita para ajustar.","slider")
            row("mute","Silenciar",mute,"Silencia ou reativa o som.","choice")
            row("audio-output","Saída de áudio",dict(out).get(active,active),"Selecione a saída de áudio; alteração imediata.","choice")
        except Exception:row("","Áudio indisponível","","Nenhuma saída disponível.","info")
    elif page=="game-video":
        row("game-display","Escala padrão",pref("game-display","original"),"Preferência usada quando não existe ajuste por console ou jogo.","choice")
        for k,name in CONSOLES.items():row("scale:"+k,name,"","Opções de escala disponíveis para este console.","page")
    elif page.startswith("scale:") and page[6:] in CONSOLES:
        con=page[6:]
        if con in MODERN:row("","Escala","Configuração do emulador","Este emulador standalone ainda não aceita o ajuste de escala do RetroLinux.","info")
        else:
            val=pref("scale-"+con,"inherit");row("console-scale","Escala","Usar escala padrão" if val=="inherit" else perf.DISPLAY_MODES.get(val,"Proporção original"),"Herdar ou definir escala exclusiva para este console.","choice")
            if con=="N64":
                row("n64-resolution","Resolução interna",pref("n64-resolution","auto"),"Resolução de renderização, conforme núcleo.","choice")
                # Available only for ParaLLEl.
                try:current=json.loads(p.read(p.emulator_choices(),"{}")).get("N64","")
                except ValueError:current=""
                if "parallel" in current.lower():row("n64-renderer","Renderizador ParaLLEl N64",pref("n64-renderer","auto"),"Renderizador do núcleo ParaLLEl.","choice")
    elif page=="fps-meter":
        for k in HUD_FIELDS:
            label,default,desc=HUD_FIELDS[k];row(k,label,yes(pref(k,default)=="true"),desc,"choice")
            if k=="hud-enabled":row("hud-position","Posição",POSITIONS.get(pref("hud-position","tl"),POSITIONS["tl"]),"Canto da tela.","choice")
        row("hud-interval","Intervalo de atualização",dict([("0.5","0,5 s"),("1","1 s"),("2","2 s")]).get(pref("hud-interval","1"),"1 s"),"Frequência de atualização; intervalos maiores reduzem o custo.","choice")
        row("meter-telemetry","Coletar métricas nos diagnósticos",yes(pref("frame-meter","on")!="off"),"Medição Libretro para os relatórios, independente da exibição.","choice")
    else:return False
    return True

def options(page,k,run):
    if (page,k) in {("category-system","reset-defaults"),("advanced-settings","factory-reset"),("retrolinux-performance","calibrate")}:return CONFIRM
    if (page,k) in {("advanced-settings","suspend-enabled"),("advanced-settings","battery-visible"),("advanced-settings","terminal-enabled"),("system-general","ntp"),("retrolinux-performance","game-mode")}:return YES
    if page=="fps-meter":
        if k in HUD_FIELDS or k=="meter-telemetry":return YES
        if k=="hud-position":return list(POSITIONS.items())
        if k=="hud-interval":return [("0.5","0,5 s"),("1","1 s"),("2","2 s")]
        return []
    if page=="pavucontrol" and k=="audio-output":
        try:return sinks(run)[1]
        except Exception:return []
    if page=="pavucontrol" and k=="volume":return [(str(i),str(i)+"%") for i in range(101)]
    if page.startswith("scale:") and k=="console-scale":return [("inherit","Usar escala padrão")]+[(k,v) for k,v in perf.DISPLAY_MODES.items() if k!="inherit"]
    if page=="arandr" and k=="screen-mode":
        try:
            ds=r12.displays();d=next((x for x in ds if x["primary"]),next((x for x in ds if x["current"]),ds[0]))
            return [("auto","Automática (recomendada)")]+[(m,m) for m in d["modes"]]
        except Exception:return []
    return None

def factory_reset(home=None):
    """Erase only dedicated roots, never follow links or traverse mounted directories."""
    home=Path.home() if home is None else Path(home)
    if home.is_symlink() or home.resolve()==Path("/"):raise ValueError("Pasta pessoal inválida.")
    roots=[home/x for x in ("RetroLinux",".config/retrolinux",".config/retroarch",".local/share/retrolinux",".local/state/retrolinux",".cache/retrolinux")]
    # Check every root BEFORE deletion, including bind mounts on the same filesystem.
    mounts=[]
    try:
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            mounts.append(Path(re.sub(r"\\([0-7]{3})",lambda m:chr(int(m[1],8)),line.split()[4])))
    except OSError:raise ValueError("Não foi possível verificar as montagens.")
    for root in roots:
        for q in [root,*root.parents]:
            if q==home:break
            if q.is_symlink():raise ValueError("Pasta de dados vinculada; reset cancelado.")
        if any(m==root or m.is_relative_to(root) for m in mounts):raise ValueError("Há uma mídia montada nos dados. Desmonte-a antes do reset.")
    for root in roots:
        if root.is_dir():shutil.rmtree(root)
        elif root.exists():root.unlink()
    d=home/".local/share/applications"
    if not any(q.is_symlink() for q in (d,d.parent,d.parent.parent)) and not any(m==d or m.is_relative_to(d) for m in mounts):
        for f in d.glob("retrolinux-webapp-*.desktop"):f.unlink(missing_ok=True)
    for folder in ("Jogos","BIOS","Downloads","Saves","States","Screenshots","Config","Playlists","Perfis"):
        (home/"RetroLinux"/folder).mkdir(parents=True,exist_ok=True)
    p.atomic(home/".config/retrolinux/first-run-pending","1\n")

def act(page,k,v,run):
    if page=="advanced-settings" and k in ("suspend-enabled","battery-visible","terminal-enabled"):
        if v not in ("true","false"):raise ValueError("Opção inválida.")
        if k=="terminal-enabled" and v=="true" and not (shutil.which("xterm") or shutil.which("x-terminal-emulator")):
            if p.is_live_boot():raise ValueError("Terminal indisponível na sessão Live.")
            # Older installed releases may not include xterm. This explicit
            # opt-in uses the existing authenticated Debian maintenance helper.
            run("pkexec","/usr/local/libexec/retrolinux-maintenance","terminal",timeout=240)
            if not shutil.which("xterm"):raise RuntimeError("Não foi possível instalar o terminal.")
        save(k,v);return True
    if page=="advanced-settings" and k=="factory-reset":
        if v=="cancel":return True
        if v!="yes" or p.is_live_boot() or perf.game_active():raise ValueError("Reset permitido somente no sistema instalado, sem jogo em execução.")
        factory_reset();run("systemctl","--no-block","reboot",timeout=8);return True
    if page=="retrolinux-performance" and k=="calibrate":
        if v=="yes":save("performance","auto");save("menu-renderer","software")
        elif v!="cancel":raise ValueError("Confirmação inválida.")
        return True
    if page=="fps-meter":
        allowed=options(page,k,run)
        if not allowed or v not in dict(allowed):raise ValueError("Opção inválida.")
        if k=="meter-telemetry":save("frame-meter","on" if v=="true" else "off")
        else:save(k,v)
        return True
    if page.startswith("scale:") and page[6:] in CONSOLES and page[6:] not in MODERN:
        if k=="console-scale":
            if v not in dict(options(page,k,run)):raise ValueError("Escala inválida.")
            save("scale-"+page[6:],v);return True
        if page=="scale:N64" and k in ("n64-resolution","n64-renderer"):
            if v not in (perf.N64_RESOLUTIONS if k=="n64-resolution" else perf.N64_RENDERERS):raise ValueError("Opção inválida.")
            save(k,v);return True
    if page=="pavucontrol" and k=="audio-output":
        old,out=sinks(run)
        if v not in dict(out):raise ValueError("Saída indisponível.")
        run("pactl","set-default-sink",v)
        try:
            for line in run("pactl","list","short","sink-inputs").splitlines():
                if line.split() and line.split()[0].isdigit():run("pactl","move-sink-input",line.split()[0],v)
        except Exception:pass
        return True
    if page=="arandr" and k=="return-display":r12.return_display();return True
    return False
