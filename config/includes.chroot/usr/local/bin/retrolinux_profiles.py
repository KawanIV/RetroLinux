"""Local profile storage. Profiles are convenience separation, not OS security accounts."""
import os
import re
import tempfile
import uuid
from pathlib import Path
import time
from urllib.parse import quote, unquote

def base():
    return Path.home() / ".config/retrolinux"

def read(path, default=""):
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return default

def atomic(path, text):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def valid(pid):
    return pid == "default" or bool(re.fullmatch(r"[0-9a-f]{32}", pid))

def profile(pid=None):
    if pid is None:
        pid = active()
    if not valid(pid):
        raise ValueError("Perfil inválido.")
    return base() / "profiles" / pid

def active():
    pid = read(base() / "active-profile", "default")
    return pid if valid(pid) and (pid == "default" or (profile(pid) / "name").is_file()) else "default"

def select(pid):
    if not valid(pid) or (pid != "default" and not (profile(pid) / "name").is_file()):
        raise ValueError("Perfil inexistente.")
    atomic(base() / "active-profile", pid + "\n")
    slots=read(base()/"player-profiles").splitlines()
    if slots:
        slots=(slots+[""]*4)[:4];slots[0]=pid
        for i in range(1,4):
            if slots[i]==pid:slots[i]=""
        atomic(base()/"player-profiles","\n".join(slots)+"\n")

def data_root(pid=None):
    pid = active() if pid is None else pid
    root = Path.home() / "RetroLinux"
    return root if pid == "default" else root / "Perfis" / pid

def emulator_choices():
    return base() / "emulators.json" if active() == "default" else profile() / "emulators.json"

def retroarch_config(pid=None):
    pid = active() if pid is None else pid
    return Path.home() / ".config/retroarch/retroarch.cfg" if pid == "default" else profile(pid) / "retroarch.cfg"

def ensure_profile_config(pid):
    if not valid(pid):raise ValueError("Perfil inválido.")
    if retroarch_config(pid).is_file():return
    p = profile(pid)
    root = data_root(pid)
    for folder in ("Saves", "States", "Screenshots", "Config", "Playlists"):
        (root / folder).mkdir(mode=0o700, parents=True, exist_ok=True)
    # A fresh allowlisted config: never copy prior account credentials or paths.
    cfg = {
        "libretro_directory": "/usr/lib/retrolinux/cores",
        "libretro_info_path": "/usr/share/libretro/info/",
        "system_directory": str(Path.home() / "RetroLinux/BIOS"),
        "savefile_directory": str(root / "Saves"),
        "savestate_directory": str(root / "States"),
        "screenshot_directory": str(root / "Screenshots"),
        "rgui_config_directory": str(root / "Config"),
        "playlist_directory": str(root / "Playlists"),
        "content_history_path": str(p / "content_history.lpl"),
        "content_favorites_path": str(p / "content_favorites.lpl"),
        "video_fullscreen": "true", "video_shader_enable": "false",
        "video_smooth": "false", "video_vsync": "true", "video_force_aspect": "true",
        "aspect_ratio_index": "0", "audio_driver": "pulse",
        "input_autodetect_enable": "true", "input_joypad_driver": "udev",
        "joypad_autoconfig_dir": "/usr/share/libretro/autoconfig",
        "input_quit_gamepad_combo": "0", "input_menu_toggle": "f1",
        "input_exit_emulator": "escape", "savestate_auto_save": "false",
        "savestate_auto_load": "false", "savestate_thumbnail_enable": "true",
        "sort_savefiles_enable": "true", "sort_savestates_enable": "true",
        "menu_driver": "rgui", "config_save_on_exit": "true",
        "cheevos_enable": "false", "cheevos_hardcore_mode_enable": "false",
        "cheevos_visibility_unlock": "true",
    }
    atomic(retroarch_config(pid), "".join(f'{k} = "{v}"\n' for k, v in cfg.items()))
def create(name,select_profile=True):
    name = name.strip()
    if not name or len(name) > 32 or any(ord(c) < 32 for c in name):
        raise ValueError("Informe um nome de até 32 caracteres.")
    pid = uuid.uuid4().hex
    p = profile(pid)
    ensure_profile_config(pid)
    atomic(p / "name", name + "\n")
    atomic(p / "created-at", str(int(time.time())) + "\n")
    if select_profile:select(pid)
    return pid

def is_live_boot():
    """Never run the installed welcome in a live session."""
    return (Path("/run/live/medium").exists()
            or "boot=live" in read(Path("/proc/cmdline")).split())

def first_run_pending():
    return not is_live_boot() and (base() / "first-run-pending").is_file()

def name_first_profile(name):
    if not first_run_pending():
        raise ValueError("A configuração inicial não está disponível.")
    name = name.strip()
    if not name or len(name) > 32 or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError("Informe um nome de até 32 caracteres.")
    # The first profile is the existing local profile; preserve its paths.
    atomic(profile(active()) / "name", name + "\n")

def complete_first_run():
    if not first_run_pending():
        raise ValueError("A configuração inicial não está disponível.")
    (base() / "first-run-pending").unlink()

def key(system, game):
    return quote(system + ":" + str(Path(game).absolute()), safe="")

def history(pid=None):
    out = {}
    try:
        lines=(profile(pid) / "history.tsv").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        lines=[]
    for line in lines:
        fields = line.split("\t")
        if len(fields) not in (5, 6):
            continue
        k, last, seconds, count, image = fields[:5]
        state = fields[5] if len(fields)==6 else ""
        try:
            out[k] = (int(last), int(seconds), int(count), image, state)
        except ValueError:
            continue
    return out

def update_history(pid, system, game, elapsed, screenshot="", state="", new_launch=True):
    h = history(pid)
    k = key(system, game)
    _, seconds, count, previous, previous_state = h.get(k, (0, 0, 0, "", ""))
    image = quote(str(screenshot), safe="") if screenshot else previous
    saved = quote(str(state), safe="") if state else previous_state
    h[k] = (int(time.time()), seconds + max(0, int(elapsed)), count + int(new_launch), image, saved)
    atomic(profile(pid) / "history.tsv", "".join(f"{k}\t{last}\t{seconds}\t{count}\t{img}\t{saved}\n" for k,(last,seconds,count,img,saved) in h.items()))
    atomic(profile(pid) / "last-game", k + "\n")
    try:
        from retrolinux_stats import record_month
        record_month(pid,elapsed)
    except (OSError,ValueError,OverflowError):pass

def settings(cfg):
    out = {}
    for line in read(cfg).splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return out

def ensure_thumbnail(cfg, pid):
    d = data_root(pid) / "Screenshots"
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    updates = {"savestate_thumbnail_enable": "true", "screenshot_directory": str(d)}
    old = read(cfg)
    if all(settings(cfg).get(k) == v for k, v in updates.items()):
        return
    lines = [line for line in old.splitlines() if line.partition("=")[0].strip() not in updates]
    atomic(cfg, "\n".join(lines) + "\n" + "".join(f'{k} = "{v}"\n' for k,v in updates.items()))

def state_candidates(cfg, game, pid=None):
    """Exact basename matching, including core-specific subdirectories.
    Never search another local profile's default state directory."""
    configured = settings(cfg).get("savestate_directory", "")
    roots = [Path(configured).expanduser()] if configured and configured != "default" else []
    canonical = data_root(pid) / "States"
    if canonical not in roots: roots.append(canonical)
    stem = Path(game).stem
    pattern = re.compile(re.escape(stem) + r"(?i:\.state(?:\.auto|[0-9]+)?)")
    found = {}
    for root in roots:
        try:
            for folder, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [d for d in dirs if not (Path(folder)/d).is_symlink()]
                for name in files:
                    if not pattern.fullmatch(name): continue
                    f = Path(folder)/name
                    if f.is_symlink() or not f.is_file(): continue
                    try: found[f] = f.stat().st_mtime_ns
                    except OSError: pass
        except OSError: pass
    return sorted(found, key=lambda f: found[f], reverse=True)

def recent_thumbnail(cfg, game, started=0, pid=None):
    # Native PNG can predate this launch: it is still the last saved frame.
    for state in state_candidates(cfg, game, pid):
        png = Path(str(state)+".png")
        try:
            if png.is_file() and png.stat().st_mtime >= started:
                return png
        except OSError: pass
    return ""

def latest_state(cfg, game, pid=None):
    candidates = state_candidates(cfg, game, pid)
    return candidates[0] if candidates else ""

def valid_ra_config(text):
    return bool(re.search(r'(?m)^\s*libretro_directory\s*=',text)
                and re.search(r'(?m)^\s*savefile_directory\s*=',text)
                and re.search(r'(?m)^\s*savestate_directory\s*=',text))

def recover_config(cfg):
    """Restore private last known valid backup only if active file is missing/broken."""
    backup=cfg.with_name(cfg.name+".retrolinux-backup")
    current=read(cfg)
    if valid_ra_config(current):return False
    previous=read(backup)
    if not valid_ra_config(previous):return False
    if cfg.exists():
        damaged=cfg.with_name(cfg.name+".damaged-"+str(time.time_ns()))
        # Preserve corrupt bytes rather than overwrite them.
        with cfg.open("rb") as f:
            data=f.read(2*1024*1024+1)
        if len(data)>2*1024*1024:return False
        fd=os.open(damaged,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    atomic(cfg,previous+"\n")
    return True

def backup_config(cfg):
    text=read(cfg)
    if valid_ra_config(text):
        backup=cfg.with_name(cfg.name+".retrolinux-backup")
        if read(backup)!=text:atomic(backup,text+"\n")

def visitor():
    pid=read(base()/"visitor")
    if valid(pid) and pid!="default" and (profile(pid)/"name").is_file():
        select(pid);return pid
    pid=create("Visitante")
    atomic(base()/"visitor",pid+"\n")
    return pid


def boot_id():
    return read(Path("/proc/sys/kernel/random/boot_id"))

def is_guest(pid=None):
    return (profile(pid)/"temporary-guest").is_file()

def temporary_visitor():
    current=boot_id()
    for folder in (base()/"profiles").glob("*"):
        if valid(folder.name) and folder.name!="default" and read(folder/"temporary-guest") == current and current:
            select(folder.name);return folder.name
    pid=create("Visitante (temporário)",select_profile=False)
    atomic(profile(pid)/"temporary-guest",current+"\n")
    select(pid);return pid

def cleanup_guests():
    """Delete only profiles deliberately marked temporary, never ordinary profiles."""
    import shutil
    current=boot_id()
    if not current:return
    for folder in (base()/"profiles").glob("*"):
        if folder.is_symlink() or not valid(folder.name) or folder.name=="default":continue
        marker=read(folder/"temporary-guest")
        if not re.fullmatch(r"[0-9a-f-]{36}",marker) or marker==current:continue
        if active()==folder.name:select("default")
        root=data_root(folder.name)
        if root.is_dir() and not root.is_symlink():shutil.rmtree(root)
        shutil.rmtree(folder)

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--cleanup-guests"]:cleanup_guests()
