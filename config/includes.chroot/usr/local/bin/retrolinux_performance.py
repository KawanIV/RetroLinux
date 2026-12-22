"""Opt-in, per-launch emulator profiles. Never changes the saved configuration."""
import os
from pathlib import Path
import tempfile
import retrolinux_profiles as profiles

MODES={"auto":"Automático","legacy":"Hardware antigo","balanced":"Equilibrado","quality":"Alta performance","custom":"Personalizado"}
def selected():
    mode=profiles.read(profiles.base()/"performance","auto")
    return mode if mode in MODES else "auto"

def memory_mib():
    try:
        return os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGESIZE")//1048576
    except (OSError,ValueError):return 0

def effective(mode=None):
    mode=mode or selected()
    if mode=="auto":
        return "legacy" if (os.cpu_count() or 1)<=2 or 0<memory_mib()<=1536 else "balanced"
    return mode

def tuning(mode,system):
    # Never change the core, save state, input, timing, Hardcore or audio driver.
    if mode=="legacy":
        return {"video_shader_enable":"false","video_smooth":"false",
                "rewind_enable":"false","run_ahead_enabled":"false",
                "video_frame_delay":"0","video_hard_sync":"false"}
    return {}

class LaunchProfile:
    def __init__(self,system):
        self.mode=effective();self.values=tuning(self.mode,system) if selected()=="legacy" else {};self.tmp=None
    def prepare(self,args):
        if not self.values:return args
        # Explicit per-launch override; do not persist preferences applied here.
        try:
            self.tmp=tempfile.TemporaryDirectory(prefix="retrolinux-performance-")
            path=Path(self.tmp.name)/"performance.cfg"
            profiles.atomic(path, "".join(f'{k} = "{v}"\n' for k,v in self.values.items())+'config_save_on_exit = "false"\n')
            return args[:3]+["--appendconfig",str(path)]+args[3:]
        except OSError:
            self.close();return args
    def close(self):
        if self.tmp:
            self.tmp.cleanup();self.tmp=None

def game_guard():
    """Advisory game lock; process death releases it without stale markers."""
    import fcntl
    try:
        path=profiles.base()/"game.lock";path.parent.mkdir(parents=True,exist_ok=True)
        f=path.open("a")
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:f.close();return None
        return f
    except OSError:return None

def game_active():
    import fcntl
    try:
        with (profiles.base()/"game.lock").open("r") as f:
            try:fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB);return False
            except BlockingIOError:return True
    except OSError:return False
