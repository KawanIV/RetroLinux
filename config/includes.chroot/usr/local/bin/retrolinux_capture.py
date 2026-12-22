"""Native thumbnail first; near-exit native screenshot fallback for double Escape."""
import os
from pathlib import Path
import shutil
import tempfile
import re
import struct
import hashlib
import time
import retrolinux_profiles as profiles
import retrolinux_log as diag

KEYS=("input_screenshot","screenshot_directory","video_gpu_screenshot","screenshot_show_notification")
def valid_png(path):
    try:
        if path.stat().st_size>8*1024*1024:return False
        with path.open("rb") as f:h=f.read(24)
        return len(h)==24 and h[:8]==b"\x89PNG\r\n\x1a\n" and h[12:16]==b"IHDR" and all(0<v<=2048 for v in struct.unpack(">II",h[16:24]))
    except (OSError,ValueError):return False

class Capture:
    def __init__(self,cfg,pid,game):
        self.cfg=cfg; self.pid=pid; self.game=game; self.tmp=None;self.overlay=None
        self.previous={};self.updates={};self.started=time.time()
    def prepare(self,args):
        settings=profiles.settings(self.cfg)
        if settings.get("savestate_auto_save")!="true" or settings.get("quit_press_twice","true")!="true" or settings.get("input_exit_emulator","escape")!="escape":
            return args
        if settings.get("cheevos_enable")=="true" and settings.get("cheevos_hardcore_mode_enable")=="true":return args
        try:
            root=profiles.data_root(self.pid)/"Screenshots"
            root.mkdir(mode=0o700,parents=True,exist_ok=True)
            self.tmp=tempfile.TemporaryDirectory(prefix=".captura-",dir=root)
            folder=Path(self.tmp.name);self.overlay=folder/"capture.cfg"
            self.updates={"input_screenshot":"escape","screenshot_directory":str(folder)}
            self.previous={k:settings.get(k) for k in self.updates}
            profiles.atomic(self.overlay,"".join(f'{k} = "{v}"\n' for k,v in self.updates.items()))
            return args[:3]+["--appendconfig",str(self.overlay)]+args[3:]
        except OSError:
            self.close();return args
    def close(self):
        if self.tmp is None:return
        # RetroArch may persist appendconfig settings on exit; restore only the
        # overlay keys that are still equal to our temporary values.
        try:
            current=profiles.settings(self.cfg)
            restore={k:v for k,v in self.previous.items() if current.get(k)==self.updates.get(k)}
            if restore:
                lines=[l for l in self.cfg.read_text().splitlines() if l.partition("=")[0].strip() not in restore]
                lines.extend(f'{k} = "{v}"' for k,v in restore.items() if v is not None)
                profiles.atomic(self.cfg,"\n".join(lines)+"\n")
        except OSError:diag.log("falhas","restauracao_config_captura_falhou",True)
        try:self.tmp.cleanup()
        except OSError:pass
        self.tmp=None
    def finish(self,state,native):
        try:
            if native and state and Path(native)==Path(str(state)+".png") and valid_png(Path(native)):
                diag.log("emuladores","captura_estado_nativa",True);return native
            if not state or self.tmp is None:return ""
            st=Path(state)
            # Only associate a screenshot when a *new* save state was written.
            if st.stat().st_mtime < self.started:return ""
            candidates=[p for p in Path(self.tmp.name).glob("*.png") if valid_png(p) and abs(st.stat().st_mtime-p.stat().st_mtime)<=4 and p.stat().st_mtime>=self.started]
            if not candidates:return ""
            shot=max(candidates,key=lambda p:p.stat().st_mtime)
            dest=profiles.data_root(self.pid)/"Screenshots"/("estado-"+hashlib.sha256(str(Path(self.game).absolute()).encode()).hexdigest()+".png")
            os.replace(shot,dest)
            diag.log("emuladores","captura_proxima_saida",True,delta_ms=round((st.stat().st_mtime-dest.stat().st_mtime)*1000))
            return dest
        except OSError:return ""
