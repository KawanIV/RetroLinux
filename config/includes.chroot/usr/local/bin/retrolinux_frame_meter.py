"""Real libretro callback telemetry; no overlays, screenshots, network or ROM names."""
import os, shutil, struct, tempfile, time
from pathlib import Path
import retrolinux_log as diag

LIBRARY=Path('/usr/local/libexec/retrolinux-libretro-meter.so')
SIGNATURE=0x524c4d4554455231
HIST=32
WORDS=HIST+501
FORMAT=struct.Struct('<'+'Q'*WORDS)
CONTEXTS={0:'software',1:'opengl',2:'gles2',3:'opengl_core',4:'gles3',5:'gles_version',6:'vulkan',7:'d3d11',8:'d3d10',9:'d3d12',10:'d3d9'}

def decode(raw):
    if len(raw)!=FORMAT.size:return None
    a=FORMAT.unpack(raw)
    if a[0]%2 or a[1]!=SIGNATURE:return None
    return a

def metrics(a):
    (_,_,runs,n,total,minimum,maximum,gaps,video,duplicate,target,audio,short,w,h,context,active,windows,lo,hi)=a[:20]
    out={'metric_source':'libretro_run','fps_status':'available' if n and total else 'insufficient_frames',
         'run_frames':runs,'frame_intervals':n,'video_callbacks':video,'duplicate_callbacks':duplicate,
         'long_gaps':gaps,'audio_frames':audio,'audio_short_writes':short,
         'dropped_frames_status':'unavailable','audio_underruns_status':'unavailable',
         'render_context':CONTEXTS.get(context,'unknown'),'internal_width':w,'internal_height':h}
    if target:out['target_fps']=round(target/1000,3)
    if n and total:
        out.update(game_fps=round(n*1e9/total,3),game_frame_ms=round(total/n/1e6,3),
                   frame_min_ms=round(minimum/1e6,3),frame_max_ms=round(maximum/1e6,3),
                   active_seconds=round(active/1e9,3))
        if target:
            out['emulation_speed_pct']=round(out['game_fps']*100000/target,2)
            # Conservative count: bins whose lower edge is already over the target budget.
            threshold=min(501,int(1000000/target)+2)
            if sum(a[HIST:])==n:out['frame_budget_misses']=sum(a[HIST+threshold:])
        if windows:out.update(game_fps_min=round(lo/1000,3),game_fps_max=round(hi/1000,3),fps_windows=windows)
        # Conservative approximate mean of the slowest 1% of measured intervals.
        # 1 ms bins; no fabricated precision and no claim of displayed FPS.
        if n>=100 and sum(a[HIST:])==n:
            need=max(1,(n+99)//100);remaining=need;weighted=0
            for i in range(500,0,-1):
                selected=min(remaining,a[HIST+i]);weighted+=selected*i;remaining-=selected
                if not remaining:break
            if not remaining and weighted:out['game_fps_1pct_low']=round(1000*need/weighted,2)
    return out

class FrameMeter:
    def __init__(self,console,library=LIBRARY,core=""):
        self.console=console;self.core=core;self.library=Path(library);self.tmp=None;self.file=None;self.last=None
        self.status='unavailable';self.underruns=0
    def prepare(self,args,env):
        # Keep real core identity (filename and libretro API) and users' saves.
        # If the meter itself is unavailable, launch the real core unchanged.
        try:
            if env.get('RETROLINUX_DISABLE_METER')=='1':self.status='disabled';return args
            if not self.library.is_file():return args
            index=args.index('-L')+1;real=Path(args[index]).resolve(strict=True)
            self.tmp=tempfile.TemporaryDirectory(prefix='retrolinux-frames-')
            root=Path(self.tmp.name)
            if os.statvfs(root).f_flag & getattr(os,'ST_NOEXEC',8):self.close();return args
            self.file=root/'counters.bin'
            with self.file.open('xb') as f:f.truncate(FORMAT.size)
            self.file.chmod(0o600)
            proxy=root/real.name
            shutil.copyfile(self.library,proxy);proxy.chmod(0o500)
            env['RETROLINUX_REAL_CORE']=str(real);env['RETROLINUX_METER_FILE']=str(self.file)
            result=list(args);result[index]=str(proxy);self.status='no_callbacks';return result
        except (OSError,ValueError,IndexError):
            self.close();return args
    def snapshot(self):
        if self.file is None:return self.last
        try:
            for _ in range(3):
                raw=self.file.read_bytes()
                a=decode(raw)
                if a is not None and raw[:8]==self.file.read_bytes()[:8]:
                    self.last=metrics(a);return self.last
        except OSError:pass
        return self.last
    def emit(self,final=False):
        v=self.snapshot()
        if v is None:v={'metric_source':'none','fps_status':self.status,'dropped_frames_status':'unavailable','audio_underruns_status':'unavailable'}
        else:v=dict(v)
        if self.underruns:
            v.update(audio_underrun_reports=self.underruns,audio_underruns_status='reported')
        v['console']=self.console
        if self.core:v['core']=self.core
        diag.log('emuladores','video_summary' if final else 'video_metric',critical=final,**v)
        return v
    def text(self,line):
        if 'underrun' in line.lower() and 'audio' in line.lower():self.underruns+=1
    def close(self):
        if self.tmp:self.tmp.cleanup();self.tmp=None
        self.file=None
