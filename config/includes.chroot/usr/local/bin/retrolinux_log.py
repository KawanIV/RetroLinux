"""Bounded, best-effort persistent diagnostics. Never record config or command lines."""
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import time
import zipfile
import tempfile

CHANNELS = ("sistema", "interface", "desempenho", "emuladores", "falhas", "artes", "benchmark")
LIMIT = 512 * 1024
KEEP = 3
MIN_FREE = 8 * 1024 * 1024

def root():
    return Path.home() / "RetroLinux/Diagnosticos"

def external():
    try:
        path = Path((Path.home()/".config/retrolinux/diagnostic-destination").read_text().strip())
        # Only a mounted, existing writable media path; do not recreate a missing drive.
        path = path.resolve(strict=True)
        if not path.is_dir() or not os.access(path, os.W_OK):
            return None
        if not any(p.is_mount() and p != Path("/") for p in (path, *path.parents)):
            return None
        if path.is_relative_to(Path.home().resolve()):
            return None
        return path/"RetroLinux-Diagnosticos"
    except (OSError, ValueError, RuntimeError):
        return None

def boot_id():
    try: return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError: return "unknown"

BOOT = boot_id()

def scrub(value):
    # Diagnostics never reads RetroArch configuration or process arguments.
    s=str(value).replace("\r"," ").replace("\n"," ")[:4000]
    s=re.sub(r'(?i)(password|passwd|senha|token|authorization|cookie|api[_ -]?key|secret|cheevos_username)\s*[:=]\s*(?:"[^"]*"|[^\s,;]+)',r'\1=[REMOVIDO]',s)
    s=re.sub(r'(?i)https?://[^\s]+','[URL]',s)
    s=s.replace(str(Path.home()),"~")
    return s

def append_at(directory, channel, payload, critical=False):
    try:
        directory.mkdir(mode=0o700,parents=True,exist_ok=True)
        if shutil.disk_usage(directory).free < MIN_FREE:
            return False
        lock=directory/(".emuladores.lock" if channel=="emuladores" else ".lock")
        with lock.open("a") as f:
            for i in range(25 if critical else 1):
                try:
                    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                except BlockingIOError:
                    if not critical or i==24:return False
                    time.sleep(0.02)
            path=directory/(channel+".log")
            if path.exists() and path.stat().st_size+len(payload)>LIMIT:
                for i in range(KEEP,1,-1):
                    old=directory/f"{channel}.log.{i-1}"
                    if old.exists(): os.replace(old,directory/f"{channel}.log.{i}")
                os.replace(path,directory/f"{channel}.log.1")
            fd=os.open(path,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"ab") as out:
                out.write(payload)
                out.flush()
                if critical: os.fsync(out.fileno())
        return True
    except (OSError, ValueError):
        return False

def log(channel,event,critical=False,**fields):
    if channel not in CHANNELS: return False
    record={"timestamp":datetime.datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "boot":BOOT,"uptime_s":round(time.monotonic(),3),"event":scrub(event)}
    launch_id=os.environ.get("RETROLINUX_LAUNCH_ID","")
    if channel=="emuladores" and re.fullmatch(r"[a-f0-9]{32}",launch_id):record["launch_id"]=launch_id
    record.update({k:(v if isinstance(v,(int,float,bool)) else scrub(v)) for k,v in fields.items()})
    payload=(json.dumps(record,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    ok=append_at(root(),channel,payload,critical)
    dest=external()
    if dest is not None: append_at(dest,channel,payload,critical)
    if critical and channel in ("falhas","benchmark","emuladores") and (Path.home()/".config/retrolinux/remote-diagnostics/settings.json").is_file():
        try:
            from retrolinux_remote import on_event
            on_event(channel,event,fields)
        except (OSError,ValueError,ImportError):pass
    return ok

def sync_logs():
    # Critical events fsync individually; periodic sync bounds loss of ordinary samples.
    for directory in (root(),external()):
        if directory is None: continue
        for channel in CHANNELS:
            try:
                with (directory/(channel+".log")).open("rb") as f: os.fsync(f.fileno())
            except OSError: pass

def export(path, summary="",extra=None):
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix=".diagnostico-",suffix=".zip",dir=path.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("resumo.txt",summary)
            for name, data in (extra or {}).items():
                if name in ("diagnostico-completo.json","historico-diagnosticos.json","relatorio.json"):
                    z.writestr(name,json.dumps(data,ensure_ascii=False,indent=2))
            for directory,prefix in ((root(),"local"),(external(),"externo")):
                if directory is None: continue
                for channel in CHANNELS:
                    for suffix in ("",*(f".{i}" for i in range(1,KEEP+1))):
                        name=channel+".log"+suffix
                        try:
                            p=directory/name
                            if p.is_symlink(): continue
                            with p.open("rb") as f: data=f.read(LIMIT+8192)
                            z.writestr(prefix+"/"+name,data)
                        except OSError: pass
        os.replace(tmp,path)
    finally: Path(tmp).unlink(missing_ok=True)
