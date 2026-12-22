"""Associate a native thumb or an X11 window capture with a newly saved state."""
import os
from pathlib import Path
import tempfile
import struct
import hashlib
import time
import subprocess
import retrolinux_profiles as profiles
import retrolinux_log as diag

def valid_png(path):
    try:
        if path.stat().st_size>8*1024*1024:return False
        with path.open("rb") as f:h=f.read(24)
        return len(h)==24 and h[:8]==b"\x89PNG\r\n\x1a\n" and h[12:16]==b"IHDR" and all(0<v<=2048 for v in struct.unpack(">II",h[16:24]))
    except (OSError,ValueError):return False

class Capture:
    def __init__(self,cfg,pid,game):
        self.cfg=cfg;self.pid=pid;self.game=game;self.tmp=None;self.worker=None
        self.started=time.time()
    def prepare(self,args):
        settings=profiles.settings(self.cfg)
        if settings.get("savestate_auto_save")!="true" or settings.get("input_exit_emulator","escape")!="escape":return args
        if settings.get("cheevos_enable")=="true" and settings.get("cheevos_hardcore_mode_enable")=="true":return args
        try:
            root=profiles.data_root(self.pid)/"Screenshots"
            root.mkdir(mode=0o700,parents=True,exist_ok=True)
            self.tmp=tempfile.TemporaryDirectory(prefix=".captura-",dir=root)
        except OSError:diag.log("emuladores","captura_diretorio_indisponivel",True)
        # NEVER remap Escape or modify the emulator config.
        return args
    def start(self,proc):
        if self.tmp is None:return
        if not os.environ.get("DISPLAY"):
            diag.log("emuladores","captura_x11_sem_display");return
        try:
            self.worker=subprocess.Popen(["/usr/local/bin/retrolinux-capture-x11",str(proc.pid),self.tmp.name],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:diag.log("emuladores","captura_x11_indisponivel",True)
    def stop(self):
        if self.worker is not None:
            try:self.worker.wait(timeout=0.6)
            except subprocess.TimeoutExpired:
                self.worker.terminate()
                try:self.worker.wait(timeout=0.6)
                except subprocess.TimeoutExpired:self.worker.kill();self.worker.wait()
            self.worker=None
    def close(self):
        self.stop()
        if self.tmp is not None:
            try:self.tmp.cleanup()
            except OSError:pass
            self.tmp=None
    def finish(self,state,native):
        self.stop()
        try:
            if not state:return ""
            st=Path(state)
            if st.stat().st_mtime<self.started:return ""
            if native and Path(native)==Path(str(state)+".png") and Path(native).stat().st_mtime>=self.started and valid_png(Path(native)):
                diag.log("emuladores","captura_estado_nativa",True);return native
            if self.tmp is None:return ""
            candidates=[p for p in Path(self.tmp.name).glob("*.png") if valid_png(p) and abs(st.stat().st_mtime-p.stat().st_mtime)<=6 and p.stat().st_mtime>=self.started]
            if not candidates:
                diag.log("emuladores","captura_estado_sem_imagem",True);return ""
            shot=max(candidates,key=lambda p:p.stat().st_mtime)
            dest=profiles.data_root(self.pid)/"Screenshots"/("estado-"+hashlib.sha256(str(Path(self.game).absolute()).encode()).hexdigest()+".png")
            os.replace(shot,dest)
            diag.log("emuladores","captura_x11_proxima_saida",True,delta_ms=round((st.stat().st_mtime-dest.stat().st_mtime)*1000))
            return dest
        except OSError:return ""
