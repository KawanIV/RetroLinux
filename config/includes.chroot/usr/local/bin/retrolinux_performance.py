"""Opt-in, per-launch emulator profiles. Never changes the saved configuration."""
import os
from pathlib import Path
import tempfile
import json
import hashlib
import retrolinux_profiles as profiles

MODES={"auto":"Automático","legacy":"Hardware antigo","balanced":"Equilibrado","quality":"Alta performance","custom":"Personalizado"}
N64_RENDERERS={"auto":"Automático (Glide64 no modo legado)","core-default":"Padrão do núcleo","glide64":"Glide64 (leve)","rice":"Rice (experimental, mais leve)"}
N64_RESOLUTIONS={"auto":"Automática (320 × 240 no legado)","core-default":"Padrão do núcleo","320x240":"320 × 240 (leve)","640x480":"640 × 480"}
DISPLAY_MODES={"inherit":"Usar configuração global","original":"Proporção original","fit":"Ajustar ao monitor","integer":"Escala inteira","stretch":"Preencher (deforma)"}
def game_path(key):
    return profiles.profile()/"game-options"/(hashlib.sha256(key.encode()).hexdigest()+".json")
def game_options(key):
    try:
        data=json.loads(game_path(key).read_text())
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):return {}
def save_game_option(key,option,value):
    allowed={"performance": {"inherit",*MODES},"display":set(DISPLAY_MODES)}
    if option not in allowed or value not in allowed[option]:raise ValueError("Opção inválida")
    data=game_options(key);data[option]=value;profiles.atomic(game_path(key),json.dumps(data)+"\n")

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
        if (os.cpu_count() or 1)<=2 or 0<memory_mib()<=1536:return "legacy"
        try:
            with (profiles.base()/"benchmarks.jsonl").open("rb") as f:
                f.seek(max(0,f.seek(0,2)-262144));lines=f.read().splitlines()
            last=json.loads(lines[-1])
            if last.get("ram_mib")==memory_mib() and last.get("logical_cpus")==os.cpu_count() and last.get("ui_animation_p95_ms",0)>25:return "legacy"
        except (OSError,ValueError,IndexError,TypeError):pass
        return "balanced"
    return mode

def tuning(mode,system):
    # Never change the core, save state, input, timing, Hardcore or audio driver.
    if mode=="legacy":
        return {"video_shader_enable":"false","video_smooth":"false",
                "rewind_enable":"false","run_ahead_enabled":"false",
                "video_frame_delay":"0","video_hard_sync":"false"}
    return {}

def resolve_display(system,game=None):
    mode=game_options(profiles.key(system,game)).get("display","inherit") if game else "inherit"
    if mode not in DISPLAY_MODES or mode=="inherit":
        mode=profiles.read(profiles.base()/("scale-"+system),"inherit")
    if mode not in DISPLAY_MODES or mode=="inherit":
        mode=profiles.read(profiles.base()/"game-display","original")
    return mode if mode in DISPLAY_MODES and mode!="inherit" else "original"

def launch_tuning(system, game=None):
    # The default RetroArch f key toggles fullscreen; F9 mutes audio.
    # Keep gaming controls free of these shortcuts, even on migrated profiles.
    out={"video_fullscreen_x":"0","video_fullscreen_y":"0","input_toggle_fullscreen":"nul","input_mute_toggle":"nul",
         "input_toggle_fast_forward":"nul","input_hold_fast_forward":"nul",
         "input_netplay_flip_players":"nul","input_quit_gamepad_combo":"0","input_menu_toggle_gamepad_combo":"0"}
    if system=="N64":
        out.update({"input_player1_l_x_minus":"left","input_player1_l_x_plus":"right",
                    "input_player1_l_y_minus":"up","input_player1_l_y_plus":"down",
                    "input_player1_up":"nul","input_player1_down":"nul",
                    "input_player1_left":"nul","input_player1_right":"nul"})
    if profiles.read(profiles.base()/"controller-mode","auto")=="generic":
        out.update({"input_player1_joypad_index":"0","input_player1_a_btn":"1","input_player1_b_btn":"0","input_player1_x_btn":"3","input_player1_y_btn":"2","input_player1_l_btn":"4","input_player1_r_btn":"5","input_player1_select_btn":"6","input_player1_start_btn":"7","input_player1_l_x_minus_axis":"-0","input_player1_l_x_plus_axis":"+0","input_player1_l_y_minus_axis":"-1","input_player1_l_y_plus_axis":"+1"})
    mode=resolve_display(system,game)
    # Debian 13 RetroArch 1.20: 22 = core-provided aspect, not custom viewport.
    # Emit ALL flags to replace stale per-profile values and avoid inheriting stretch.
    out.update({"video_force_aspect":"false" if mode=="stretch" else "true",
                "aspect_ratio_index":"22","video_scale_integer":"true" if mode=="integer" else "false",
                "video_scale_integer_overscale":"false","video_fullscreen":"true"})
    return out

class LaunchProfile:
    def __init__(self,system,game=None,core=""):
        requested=game_options(profiles.key(system,game)).get("performance","inherit") if game else "inherit"
        if requested not in MODES:requested=selected()
        self.mode=effective(requested);self.values=tuning(self.mode,system) if requested in ("auto","legacy") else {};self.values.update(launch_tuning(system,game));self.tmp=None
        self.n64_resolution="auto";self.n64_renderer="auto";self.core_options={}
        if system=="N64" and core in ("mupen64plus_next_libretro","parallel_n64_libretro","retro64_fbconv_libretro"):
            next_based=core!="parallel_n64_libretro"
            # Retro64 shares its upstream library name; isolate its saves/states.
            # The existing Mupen64Plus-Next files must never be overwritten.
            if core=="retro64_fbconv_libretro":
                root=profiles.data_root(profiles.active())
                self.values.update({"savefile_directory":str(root/"Saves"/"Retro64-0.5.1"),
                                    "savestate_directory":str(root/"States"/"Retro64-0.5.1")})
            value=profiles.read(profiles.base()/"n64-resolution","auto")
            if value not in N64_RESOLUTIONS:value="auto"
            self.n64_resolution="320x240" if value=="auto" and self.mode=="legacy" else value
            if self.n64_resolution in ("320x240","640x480"):
                key="mupen64plus-43screensize" if next_based else "parallel-n64-screensize"
                self.core_options[key]=self.n64_resolution
                if next_based:
                    self.core_options["mupen64plus-aspect"]="4:3"
            if core=="parallel_n64_libretro":
                renderer=profiles.read(profiles.base()/"n64-renderer","auto")
                if renderer not in N64_RENDERERS:renderer="auto"
                self.n64_renderer="glide64" if renderer=="auto" and self.mode=="legacy" else renderer
                if self.n64_renderer in ("glide64","rice"):
                    self.core_options["parallel-n64-gfxplugin"]=self.n64_renderer
    def prepare(self,args):
        if not self.values:return args
        # Explicit per-launch override; do not persist preferences applied here.
        try:
            for key in ("savefile_directory","savestate_directory"):
                if key in self.values:Path(self.values[key]).mkdir(mode=0o700,parents=True,exist_ok=True)
            self.tmp=tempfile.TemporaryDirectory(prefix="retrolinux-performance-")
            path=Path(self.tmp.name)/"performance.cfg"
            if self.core_options:
                # RetroArch's dedicated core options path; copy only options, never saves.
                import re
                cfg=profiles.retroarch_config()
                selected=profiles.settings(cfg).get("core_options_path","")
                source=Path(selected).expanduser() if selected else cfg.parent/"retroarch-core-options.cfg"
                old=profiles.read(source)
                for key,value in self.core_options.items():
                    old=re.sub(r'^\s*'+re.escape(key)+r'\s*=.*\n?', '',old,flags=re.M)
                    old=old.rstrip()+'\n'+key+' = "'+value+'"\n'
                option=path.parent/"core-options.cfg"
                profiles.atomic(option,old)
                self.values["core_options_path"]=str(option)
                self.values["game_specific_options"]="false"
            profiles.atomic(path, "".join(f'{k} = "{v}"\n' for k,v in self.values.items())+'config_save_on_exit = "false"\n')
            if "--appendconfig" in args:
                args=list(args);i=args.index("--appendconfig")+1;args[i]+="|"+str(path);return args
            return args[:3]+["--appendconfig",str(path)]+args[3:]
        except OSError:
            self.close()
            if "savestate_directory" in self.values:raise RuntimeError("Não foi possível separar os saves e estados do Retro64.")
            return args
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
