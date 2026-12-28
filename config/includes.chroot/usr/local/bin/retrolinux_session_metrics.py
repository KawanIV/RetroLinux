"""Low-cost game telemetry: no polling subprocesses, overlays or GPU hooks.
Only kernel counters and explicitly reported renderer metrics. No game titles."""
import os,re,time,threading
from pathlib import Path
import retrolinux_log as diag

def read(path):
    try:return Path(path).read_text()[:8192].strip()
    except OSError:return ''
def integer(path):
    try:return int(read(path))
    except ValueError:return None
def process_sample(pid):
    root=Path('/proc')/str(pid)
    try:
        stat=read(root/'stat').rsplit(')',1)[1].split()
        status=dict(l.split(':',1) for l in read(root/'status').splitlines() if ':' in l)
        ticks=int(stat[11])+int(stat[12])
        result={'ticks':ticks,'start':stat[19],'rss_kib':int(status['VmRSS'].split()[0]),'major_faults':int(stat[9])}
        return result
    except (ValueError,IndexError,KeyError):return None
def thermal():
    temps=[]
    for f in list(Path('/sys/class/thermal').glob('thermal_zone*/temp'))[:24]+list(Path('/sys/class/hwmon').glob('hwmon*/temp*_input'))[:32]:
        n=integer(f)
        if n is not None and -20000<=n<=160000:temps.append(n/1000)
    counts=[n for f in list(Path('/sys/devices/system/cpu').glob('cpu*/thermal_throttle/core_throttle_count'))[:64] if (n:=integer(f)) is not None]
    vals={}
    if temps:vals['max_thermal_c']=max(temps)
    if counts:vals['throttle_count']=sum(counts)
    return vals
def process_gpu(pid):
    # Linux DRM fdinfo: per-process accumulated engine nanoseconds.
    # Never use global GPU usage as if it belonged to this emulator.
    out={}
    root=Path('/proc')/str(pid)/'fdinfo'
    try:files=list(root.iterdir())[:256]
    except OSError:return out
    seen=set()
    for f in files:
        raw=read(f)
        client=re.search(r'^drm-client-id:\s*(\d+)',raw,re.M)
        if not client or client[1] in seen:continue
        seen.add(client[1])
        for engine,value in re.findall(r'^drm-engine-([a-zA-Z0-9_-]+):\s*(\d+)\s+ns',raw,re.M):
            out[engine]=out.get(engine,0)+int(value)
    return out
def pressure():
    for resource in ('memory','cpu','io'):
        text=read('/proc/pressure/'+resource)
        m=re.search(r'^some avg10=([0-9.]+)',text,re.M)
        if m and float(m[1])>20:return True
    return False
def parse_video_line(line):
    # Only an explicit emulator statistic; do not infer FPS from refresh rate.
    m=re.search(r'\b(?:average|actual|measured|rendered)\s+fps\s*[:=]\s*(\d+(?:\.\d+)?)',line,re.I)
    frame=re.search(r'\b(?:average|measured)\s+frame[ _-]?time\s*[:=]\s*(\d+(?:\.\d+)?)\s*ms',line,re.I)
    out={}
    if m and 0<float(m[1])<=1000:out['game_fps']=float(m[1])
    if frame and 0<float(frame[1])<=10000:out['game_frame_ms']=float(frame[1])
    return out
class SessionMetrics:
    def __init__(self,proc,console,meter=None):
        self.proc=proc;self.console=console;self.meter=meter;self.stop_event=threading.Event();self.thread=None;self.last_video=0
    def start(self):
        self.thread=threading.Thread(target=self.run,daemon=True,name='retrolinux-session-metrics');self.thread.start()
    def video(self,line):
        if time.monotonic()-self.last_video<10:return
        vals=parse_video_line(line)
        if vals and (self.meter is None or self.meter.file is None):
            self.last_video=time.monotonic();diag.log('emuladores','video_metric',console=self.console,metric_source='emulator_log',fps_status='available' if 'game_fps' in vals else 'insufficient_frames',**vals)
    def stop(self):
        self.stop_event.set()
        if self.thread:self.thread.join(timeout=.25)
    def run(self):
        # A worker, never the game/render thread. Back off during resource pressure.
        prev=process_sample(self.proc.pid);at=time.monotonic();gpu={};gpu_at=at;next_thermal=at
        while not self.stop_event.wait(5 if not pressure() else 20):
            if self.proc.poll() is not None:return
            start=time.monotonic();cpu_start=time.thread_time();current=process_sample(self.proc.pid)
            if not current:continue
            if not prev:prev=current;at=start;continue
            if current['start']!=prev['start']:return
            elapsed=max(.1,start-at)
            vals={'rss_kib':current['rss_kib'],'major_faults':current['major_faults'],'cpu_pct':round(max(0,current['ticks']-prev['ticks'])*100/os.sysconf('SC_CLK_TCK')/elapsed,2)}
            if start>=next_thermal and not pressure():
                vals.update(thermal());g=process_gpu(self.proc.pid)
                if g and gpu:
                    deltas=[v-gpu[k] for k,v in g.items() if k in gpu and v>=gpu[k]]
                    if deltas:vals['gpu_engine_pct']=round(min(100,max(deltas)/max(.1,start-gpu_at)/1e7),2)
                gpu=g;gpu_at=start;next_thermal=start+10
            vals['collection_ms']=round((time.monotonic()-start)*1000,2)
            vals['collection_cpu_ms']=round((time.thread_time()-cpu_start)*1000,3)
            diag.log('emuladores','session_sample',console=self.console,**vals)
            if self.meter is not None:self.meter.emit()
            prev=current;at=start
            # Slow probes are not repeated at the normal cadence.
            if vals['collection_ms']>25 and self.stop_event.wait(20):return
