"""R12 services: bounded XRandR commands, safe backup, local hardware diagnostics."""
import datetime, fcntl, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
import retrolinux_profiles as p

def command(*args,timeout=5):
    proc=subprocess.run(args,text=True,capture_output=True,timeout=timeout,check=True)
    return proc.stdout

def displays(raw=None):
    raw=command('xrandr','--query') if raw is None else raw
    out=[];current=None
    for line in raw.splitlines():
        m=re.match(r'^(\S+) connected(?: (primary))?(?: (\d+)x(\d+)([+-]\d+)([+-]\d+))?(?: (normal|left|right|inverted))?',line)
        if m:
            name,primary,w,h,x,y,rotate=m.groups()
            out.append(dict(name=name,primary=bool(primary),current=f'{w}x{h}' if w else '',x=int(x or 0),y=int(y or 0),rotation=rotate or 'normal',modes={}))
            current=out[-1]
        elif not line.startswith(' '):
            current=None;continue
        elif current is not None:
            m=re.match(r'^\s+(\d+x\d+)\s+(.*)',line)
            if m:
                rates=re.findall(r'\d+(?:\.\d+)?',m[2]);current['modes'][m[1]]=rates
                if '+' in m[2] and 'preferred' not in current:current['preferred']=m[1]
                if '*' in m[2]:
                    cur=re.search(r'(\d+(?:\.\d+)?)\*',m[2])
                    if cur:current['rate']=cur[1];current['current']=m[1]
    return sorted(out,key=lambda d:(not bool(re.match(r"^(eDP|LVDS|DSI)",d["name"],re.I)),d["name"]))

def snapshot(outputs):
    args=[]
    for d in outputs:
        args+=['--output',d['name']]
        if not d['current']:args+=['--off'];continue
        args+=['--mode',d['current'],'--pos',f"{d['x']}x{d['y']}",'--rotate',d['rotation']]
        if d.get('rate'):args+=['--rate',d['rate']]
        if d['primary']:args+=['--primary']
    return args

def layout(outputs,mode):
    if not outputs:raise ValueError('Nenhum monitor conectado.')
    if mode=='one':selected=outputs[:1]
    elif mode=='two' and len(outputs)>=2:selected=outputs[1:2]
    elif mode in ('mirror','extend') and len(outputs)>=2:selected=outputs[:2]
    else:raise ValueError('Conecte outro monitor.')
    args=[];x=0
    shared=[]
    if mode=='mirror':
        shared=[m for m in selected[0]['modes'] if m in selected[1]['modes']]
        if not shared:raise ValueError('Não há resolução comum para espelhamento.')
        shared.sort(key=lambda s:int(s.split('x')[0])*int(s.split('x')[1]),reverse=True)
    for d in outputs:
        args+=['--output',d['name']]
        if d not in selected:args+=['--off'];continue
        res=shared[0] if shared else d.get('preferred') or d['current'] or next(iter(d['modes']),None)
        if not res:raise ValueError('Monitor sem modos disponíveis.')
        args+=['--mode',res,'--pos',f'{x}x0','--rotate','normal']
        if d==selected[0]:args+=['--primary']
        if mode=='extend':x+=int(res.split('x')[0])
    return args

DISPLAY_TIMEOUT=10
def pending_path():return p.base()/'display-pending.json'
def display_settings():return p.base()/'display-layouts.json'
def topology(outputs):return '|'.join(sorted(d['name']+':'+(d.get('preferred') or '-')+':'+','.join(sorted(d['modes'])) for d in outputs))
def remembered():
    try:
        data=json.loads(display_settings().read_text())
        if isinstance(data,dict):return data
    except (OSError,ValueError):pass
    return {}
def remember(outputs):
    if not any(d['current'] for d in outputs):raise ValueError('Nenhuma tela ativa.')
    data=remembered();data[topology(outputs)]=snapshot(outputs)
    p.atomic(display_settings(),json.dumps(dict(list(data.items())[-8:])))
def display_lock():
    p.base().mkdir(parents=True,exist_ok=True)
    return (p.base()/'display.lock').open('a')
def apply_display(args,outputs):
    with display_lock() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        f=pending_path()
        if f.exists():raise ValueError('Confirme a mudança anterior ou espere 10 segundos.')
        state={'restore':snapshot(outputs),'token':os.urandom(16).hex()}
        p.atomic(f,json.dumps(state))
        try:
            subprocess.Popen([sys.executable,__file__,'rollback',state['token']],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            command('xrandr',*args,timeout=10)
        except Exception:
            f.unlink(missing_ok=True)
            try:command('xrandr',*state['restore'])
            except Exception:pass
            raise
def confirm_display():
    with display_lock() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not pending_path().exists():return
        remember(displays());pending_path().unlink(missing_ok=True)
def return_display():
    with display_lock() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        f=pending_path()
        if not f.exists():return
        state=json.loads(f.read_text())
        command("xrandr",*state["restore"],timeout=10)
        f.unlink(missing_ok=True)
def rollback(token):
    time.sleep(DISPLAY_TIMEOUT)
    with display_lock() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        f=pending_path()
        try:
            state=json.loads(f.read_text())
            if state['token']==token:
                try:command('xrandr',*state['restore'])
                finally:f.unlink(missing_ok=True)
        except (OSError,ValueError,subprocess.SubprocessError):pass
def restore_display(initial=False):
    with display_lock() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if initial and pending_path().exists():
            try:
                state=json.loads(pending_path().read_text())
                command('xrandr',*state['restore'],timeout=10)
            except (OSError,ValueError,KeyError,subprocess.SubprocessError):pass
            pending_path().unlink(missing_ok=True)
        elif pending_path().exists():return
        ds=displays()
        if not ds:return
        saved=remembered().get(topology(ds))
        if isinstance(saved,list) and all(isinstance(x,str) for x in saved):
            try:command('xrandr',*saved,timeout=10);return
            except (OSError,subprocess.SubprocessError):pass
        # EDID preferred mode, fallback to any supported mode. Never force a generic TV resolution.
        mode='one' if len(ds)==1 else 'extend'
        command('xrandr',*layout(ds,mode),timeout=10)
def watch_display():
    from retrolinux_performance import game_active
    last=topology(displays())
    while True:
        time.sleep(6)
        try:
            if game_active() or pending_path().exists():continue
            current=topology(displays())
            if current and current!=last:restore_display();last=current
        except (OSError,ValueError,subprocess.SubprocessError):pass

def battery(root=Path('/sys/class/power_supply')):
    for d in sorted(root.glob('*')):
        if p.read(d/'type')=='Battery':
            level=p.read(d/'capacity')
            if level.isdigit() and 0<=int(level)<=100:return level+'% • '+p.read(d/'status','')
    return 'Não informado'
def touchpads():
    try:
        result=command('xinput','--list','--name-only')
        return [x.strip() for x in result.splitlines() if re.search('touchpad|synaptics|elan|alps',x,re.I)]
    except (OSError,subprocess.SubprocessError):return []
def backup(pid=None):
    home=Path.home();target=home/'RetroLinux/Backups';target.mkdir(mode=0o700,parents=True,exist_ok=True)
    roots=[home/'.config/retrolinux/profiles',home/'RetroLinux/Saves',home/'RetroLinux/States',home/'RetroLinux/Perfis']
    if pid is not None:
        if p.is_guest(pid):raise ValueError('Visitantes temporários não são exportados.')
        root=p.data_root(pid);roots=[p.profile(pid),root/'Saves',root/'States']
    files=[]
    guests={x.name for x in (p.base()/'profiles').glob('*') if p.valid(x.name) and p.is_guest(x.name)}
    # Do not archive credentials, browser data, games or BIOS; no traversal through symlinks.
    excluded={'retroarch.cfg','ra-web-key','ra-stats.tsv','cheevos_token','content_history.lpl'}
    for r in roots:
        if not r.exists() or r.is_symlink():continue
        for d,dirs,names in os.walk(r,followlinks=False):
            dirs[:]=[n for n in dirs if not (Path(d)/n).is_symlink() and n not in ('Jogos','BIOS','Downloads','Screenshots') and n not in guests]
            for n in names:
                f=Path(d)/n
                if n not in excluded and f.is_file() and not f.is_symlink() and transfer_path(str(f.relative_to(home))):files.append(f)
    if pid is None:
        files.extend(f for key in GLOBAL_FILES if (f:=p.base()/key).is_file() and not f.is_symlink() and not (guests and key in ('active-profile','player-profiles')))
    n=sum(f.stat().st_size for f in files)
    if shutil.disk_usage(target).free<n+32*1024*1024:raise OSError('Espaço insuficiente para backup.')
    fd,temp=tempfile.mkstemp(dir=target,suffix='.part');os.close(fd)
    out=target/('RetroLinux-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.zip')
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for f in files:z.write(f,str(f.relative_to(home)))
        with zipfile.ZipFile(temp) as z:
            if z.testzip():raise OSError('Falha de integridade.')
        os.replace(temp,out);return out
    finally:Path(temp).unlink(missing_ok=True)
def backup_once():
    import fcntl
    marker=p.base()/'backup-day';marker.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    day=datetime.date.today().isoformat()
    with (marker.parent/'backup.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        if p.read(marker)==day:return
        result=backup()
        p.atomic(marker,day)
        # Retain seven automatic or manual backups, without deleting outside this directory.
        # Manual backups are not pruned automatically.
        auto=result.with_name('Auto-'+result.name);result.rename(auto)
        for old in sorted(auto.parent.glob('Auto-RetroLinux-*.zip'),reverse=True)[7:]:
            old.unlink(missing_ok=True)

# Transfer only known profile settings and game-save data. Never unpack arbitrary paths.
PROFILE_FILES={'name','emblem','created-at','ui.conf','emulators.json','history.tsv','favorites','last-game','multiplayer.tsv'}
GLOBAL_FILES={'theme','performance','menu-renderer','game-display','game-mode','controller-mode','controller-deadzone','art-auto','auto-import','apps.tsv','emulators.json','active-profile','player-profiles','ui-mode'}
def transfer_path(name):
    from pathlib import PurePosixPath
    q=PurePosixPath(name);parts=q.parts
    if q.is_absolute() or '..' in parts or '\\' in name or not parts or str(q)!=name:return False
    if parts[:3]==('.config','retrolinux','profiles') and len(parts)==5:
        return p.valid(parts[3]) and parts[4] in PROFILE_FILES
    if parts[:2]==('.config','retrolinux') and len(parts)==3:return parts[2] in GLOBAL_FILES
    if parts[:1]==('RetroLinux',):
        if len(parts)>=3 and parts[1] in ('Saves','States'):return True
        if len(parts)>=5 and parts[1]=='Perfis' and p.valid(parts[2]) and parts[3] in ('Saves','States'):return True
    return False

def restore_archive(archive):
    """Validate all archive entries first, stage then atomically replace each file.
    Existing data is backed up. No executable/config files outside the allowlist."""
    import stat
    home=Path.home()
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist()
        if not entries or len(entries)>50000:raise ValueError('Arquivo vazio ou excessivo.')
        allowed=[];seen=set();total=0
        for i in entries:
            if i.is_dir():continue
            if not transfer_path(i.filename) or i.filename in seen or stat.S_ISLNK(i.external_attr>>16):
                raise ValueError('Arquivo não permitido no backup: '+i.filename)
            seen.add(i.filename);allowed.append(i);total+=i.file_size
        if not allowed or total>shutil.disk_usage(home).free-64*1024**2:raise ValueError('Espaço insuficiente para restaurar.')
        with tempfile.TemporaryDirectory(dir=home,prefix='.retrolinux-restore-') as tmp:
            stage=Path(tmp)
            for i in allowed:
                dest=home/i.filename
                if any(q.is_symlink() for q in [dest,*dest.parents] if q!=home.parent):
                    raise ValueError('Destino contém link simbólico.')
                f=stage/i.filename;f.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as src,f.open('wb') as out:shutil.copyfileobj(src,out)
            previous=backup()
            for i in allowed:
                dest=home/i.filename;dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                f=stage/i.filename;f.chmod(0o600);os.replace(f,dest)
            for pid in (p.base()/'profiles').glob('*'):
                if p.valid(pid.name) and (pid/'name').is_file():p.ensure_profile_config(pid.name)
            return previous

def export_profile(pid=None):
    pid=pid or p.active()
    if not p.valid(pid):raise ValueError('Perfil inválido.')
    return backup(pid)

def reset_preferences():
    previous=backup()
    # Reset UI preferences only, not account information, games, profiles or saves.
    for key in GLOBAL_FILES-{'active-profile','player-profiles','apps.tsv','emulators.json'}:
        (p.base()/key).unlink(missing_ok=True)
    for pid in (p.base()/'profiles').glob('*'):
        if p.valid(pid.name) and not pid.is_symlink():
            (pid/'ui.conf').unlink(missing_ok=True)
            (pid/'emulators.json').unlink(missing_ok=True)
    return previous

def safe_mode(enabled):
    f=p.base()/'safe-mode'
    if enabled:p.atomic(f,'1\n')
    else:f.unlink(missing_ok=True)

def slot_profiles():
    values=p.read(p.base()/'player-profiles').splitlines()
    result=[p.active()]
    for i in range(1,4):
        v=values[i] if i<len(values) else ''
        result.append(v if p.valid(v) and v not in result and not p.is_guest(v) and (v=='default' or (p.profile(v)/'name').is_file()) else '')
    return result

def assign_profile(index,pid):
    if not 1<=index<4 or (pid and (not p.valid(pid) or not (p.profile(pid)/'name').is_file() and pid!='default')):raise ValueError('Perfil inválido.')
    if pid and p.is_guest(pid):raise ValueError('Selecione Visitante temporário para jogar sem perfil.')
    values=slot_profiles()
    if pid and any(v==pid for i,v in enumerate(values) if i!=index):raise ValueError('Este perfil já está associado a outro jogador.')
    values[index]=pid
    p.atomic(p.base()/'player-profiles','\n'.join(values)+'\n')

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='rollback':rollback(sys.argv[2])
    elif len(sys.argv)==2 and sys.argv[1]=='backup-once':backup_once()
    elif len(sys.argv)==2 and sys.argv[1]=='restore-display':restore_display(True)
    elif len(sys.argv)==2 and sys.argv[1]=='watch-display':watch_display()

