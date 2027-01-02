"""Optional X11 metrics HUD. No work when disabled; cadence is not displayed FPS."""
import os, sys, subprocess, time
from collections import deque
from pathlib import Path
import retrolinux_profiles as p
from retrolinux_frame_meter import decode
from retrolinux_session_metrics import read,integer

def pref(key,default="false"):return p.read(p.base()/key,default)
def hud_enabled():return pref("hud-enabled")=="true"
def start_hud(proc,file=None):
    if not hud_enabled() or not os.environ.get("DISPLAY"):return None
    try:return subprocess.Popen([sys.executable,__file__,str(proc.pid),str(file or ""),str(os.getpid())],
          stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    except OSError:return None
def stop_hud(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=.5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
def counters(file):
    if not file:return None
    try:
        raw=Path(file).read_bytes();a=decode(raw)
        if a is not None and raw[:8]==Path(file).read_bytes()[:8]:return a
    except OSError:pass
    return None
def frame_delta(old,new):
    if old is None or new is None:return None,None
    n=new[3]-old[3];ns=new[4]-old[4]
    return (n*1e9/ns,ns/n/1e6) if n>0 and ns>0 else (None,None)
def cpu_sample():
    try:
        a=list(map(int,read('/proc/stat').splitlines()[0].split()[1:9]))
        return sum(a),a[3]+a[4]
    except (ValueError,IndexError):return None
def ram():
    try:
        a={k:int(v.split()[0]) for k,v in (l.split(':',1) for l in read('/proc/meminfo').splitlines())}
        return (a['MemTotal']-a['MemAvailable'])/1048576,a['MemTotal']/1048576
    except (ValueError,KeyError,IndexError):return None
def temp(paths):
    v=[n/1000 for f in paths if (n:=integer(f)) is not None and -20000<=n<=160000]
    return max(v) if v else None
def fmt(v,pattern):return pattern%v if v is not None else "N/D"

def main(pid,file,parent):
    try:os.nice(10)
    except OSError:pass
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,Gdk,GLib
    enabled={k:pref('hud-'+k,d)=='true' for k,d in (
        ('fps','true'),('frame','true'),('cpu','true'),('gpu','true'),('ram','true'),
        ('vram','false'),('cpu-temp','false'),('gpu-temp','false'),('graph','false'))}
    position=pref('hud-position','tl');interval={'0.5':500,'1':1000,'2':2000}.get(pref('hud-interval','1'),1000)
    win=Gtk.Window(type=Gtk.WindowType.POPUP);win.set_accept_focus(False);win.set_focus_on_map(False)
    win.set_keep_above(True);win.set_decorated(False);win.set_skip_taskbar_hint(True)
    area=Gtk.DrawingArea();win.add(area);values=[];history=deque(maxlen=60)
    prev_cpu=cpu_sample() if enabled['cpu'] else None;prev_frames=counters(file)
    gpus=[d/'device' for d in Path('/sys/class/drm').glob('card[0-9]*') if d.name[4:].isdigit()]
    cpu_sensors=[];gpu_sensors=[]
    if enabled['cpu-temp'] or enabled['gpu-temp']:
        for d in Path('/sys/class/hwmon').glob('hwmon*'):
            name=read(d/'name')
            if name in ('coretemp','k10temp','zenpower','cpu_thermal','acpitz'):cpu_sensors.extend(d.glob('temp*_input'))
            elif name in ('amdgpu','nouveau','i915','xe'):gpu_sensors.extend(d.glob('temp*_input'))
    def draw(_,cr):
        cr.set_source_rgb(.075,.10,.115);cr.paint()
        cr.select_font_face('Sans',0,1);cr.set_font_size(13)
        for i,(label,value) in enumerate(values):
            y=19+21*i;cr.set_source_rgb(.53,.85,.39);cr.move_to(9,y);cr.show_text(label)
            cr.set_source_rgb(.95,.95,.95);cr.move_to(102,y);cr.show_text(value)
        if enabled['graph']:
            y=21*len(values)+7;cr.set_source_rgb(.34,.43,.39);cr.rectangle(8,y,222,39);cr.stroke()
            if len(history)>1:
                cr.set_source_rgb(.53,.85,.39)
                for i,n in enumerate(history):
                    x=9+i*220/59;yy=y+38-min(n,100)*.37
                    (cr.move_to if i==0 else cr.line_to)(x,yy)
                cr.stroke()
        return False
    begin=read('/proc/'+str(pid)+'/stat').rsplit(')',1)[-1].split()
    start=begin[19] if len(begin)>19 else None
    def update():
        nonlocal prev_cpu,prev_frames,values
        state=read('/proc/'+str(pid)+'/stat').rsplit(')',1)[-1].split()
        if len(state)<=19 or state[19]!=start or state[0]=='Z' or not Path('/proc/'+str(parent)).exists():
            Gtk.main_quit();return False
        values=[];now=counters(file);fps,ms=frame_delta(prev_frames,now);prev_frames=now
        if enabled['fps']:values.append(('FPS núcleo',fmt(fps,'%.1f')))
        if enabled['frame']:values.append(('Quadro',fmt(ms,'%.2f ms')))
        if ms is not None:history.append(ms)
        if enabled['cpu']:
            cur=cpu_sample();v=None
            if cur and prev_cpu and cur[0]>prev_cpu[0]:v=max(0,min(100,100*(1-(cur[1]-prev_cpu[1])/(cur[0]-prev_cpu[0]))))
            prev_cpu=cur;values.append(('CPU',fmt(v,'%.0f%%')))
        if enabled['gpu']:
            nums=[n for d in gpus if (n:=integer(d/'gpu_busy_percent')) is not None and 0<=n<=100]
            values.append(('GPU',fmt(max(nums) if nums else None,'%d%%')))
        if enabled['ram']:
            v=ram();values.append(('RAM',('%.1f / %.1f GiB'%v) if v else 'N/D'))
        if enabled['vram']:
            v=next(((a,b) for d in gpus if (a:=integer(d/'mem_info_vram_used')) is not None and (b:=integer(d/'mem_info_vram_total')) is not None and b>0),None)
            values.append(('VRAM',('%d / %d MiB'%(v[0]//1048576,v[1]//1048576)) if v else 'N/D'))
        if enabled['cpu-temp']:values.append(('Temp. CPU',fmt(temp(cpu_sensors),'%.0f °C')))
        if enabled['gpu-temp']:values.append(('Temp. GPU',fmt(temp(gpu_sensors),'%.0f °C')))
        if not values and not enabled['graph']:Gtk.main_quit();return False
        h=max(30,21*len(values)+7+(47 if enabled['graph'] else 0));area.set_size_request(240,h);win.resize(240,h)
        display=Gdk.Display.get_default();m=display.get_primary_monitor() or display.get_monitor(0)
        if m:
            q=m.get_geometry();win.move(q.x+(q.width-248 if position.endswith('r') else 8),q.y+(q.height-h-8 if position.startswith('b') else 8))
        area.queue_draw();return True
    area.connect('draw',draw)
    if not start:return
    # Do not grab focus or pointer. All input passes through this window.
    win.realize();win.get_window().set_pass_through(True);win.show_all()
    GLib.timeout_add(interval,update);Gtk.main()
if __name__=='__main__':
    if len(sys.argv)==4:main(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
