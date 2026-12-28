"""Independent, bounded download records. No URLs or credentials recorded."""
import json, os, time, uuid, math
from pathlib import Path
import retrolinux_profiles as p

class Transfer:
    def __init__(self, name="Arquivo", clock=time.monotonic):
        self.id=uuid.uuid4().hex;self.name=name;self.clock=clock
        self.state="active";self.fraction=0.;self.received=0;self.speed=0.
        self.last=clock();self.sample_bytes=0;self.written=-1e12
        self.publish(force=True);self.log("started")
    def log(self,state):
        try:
            import retrolinux_log as log
            log.log("interface","download_"+state,count=1)
        except (ImportError,OSError):pass
    def update(self, fraction, received):
        if self.state!="active":return
        now=self.clock();dt=now-self.last
        self.fraction=max(0.,min(1.,float(fraction))) if math.isfinite(float(fraction)) else 0.
        self.received=max(self.received,int(received))
        if dt>=.5:
            self.speed=(self.received-self.sample_bytes)/dt;self.last=now;self.sample_bytes=self.received
        self.publish()
    def finish(self,state):
        if self.state!="active":return False
        if state not in ("complete","failed","cancelled"):raise ValueError("Estado inválido")
        self.state=state
        if state=="complete":self.fraction=1.
        self.speed=0.;self.publish(force=True);self.log(state);return True
    def publish(self,force=False):
        now=self.clock()
        if not force and now-self.written<1:return
        self.written=now
        try:p.atomic(p.base()/"download-progress"/(self.id+".json"),json.dumps(dict(name=self.name,state=self.state,fraction=self.fraction,received=self.received,speed=self.speed,updated=time.time(),pid=os.getpid()),ensure_ascii=False))
        except OSError:pass

def entries(now=None,alive=None):
    now=time.time() if now is None else now
    if alive is None:
        def alive(pid):
            try:os.kill(pid,0);return True
            except (OSError,ValueError):return False
    root=p.base()/"download-progress";out=[]
    for f in list(root.glob("*.json"))[:1000]:
        try:
            d=json.loads(p.read(f));age=now-float(d["updated"])
            if age>86400:
                if d["state"]!="active" or not alive(int(d["pid"])):f.unlink(missing_ok=True);continue
            d["state"]="failed" if d["state"]=="active" and not alive(int(d["pid"])) else d["state"]
            if d["state"] not in ("active","complete","failed","cancelled"):continue
            out.append(d)
        except (ValueError,TypeError,KeyError,OSError):continue
    return sorted(out,key=lambda d:(d["state"]!="active",-float(d["updated"])))[:100]
