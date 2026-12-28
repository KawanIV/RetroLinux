"""Record explicit, local multiplayer participation without attributing online achievements."""
import json,time
from pathlib import Path
import retrolinux_profiles as p
def join(path,slot,profile,now=None):
    if not path or slot==0 or not profile or not p.valid(profile) or profile==p.active():return
    path=Path(path);now=time.monotonic() if now is None else now
    try:records=json.loads(p.read(path,"{}"))
    except ValueError:records={}
    old=records.get(str(slot))
    if old and old["profile"]==profile and old["end"] is None:return
    if old and old["end"] is None:old["end"]=now
    # Preserve earlier players on the same physical slot.
    if old:records[str(slot)+":"+str(old["start"])]=old
    records[str(slot)]={"profile":profile,"start":now,"end":None}
    p.atomic(path,json.dumps(records))
def leave(path,slot,now=None):
    if not path:return
    path=Path(path);now=time.monotonic() if now is None else now
    try:records=json.loads(p.read(path,"{}"));old=records.get(str(slot))
    except ValueError:return
    if old and old["end"] is None:old["end"]=now;p.atomic(path,json.dumps(records))
def finish(path,owner,system,game,now=None):
    if not path:return
    now=time.monotonic() if now is None else now
    try:records=json.loads(p.read(Path(path),"{}"))
    except ValueError:return
    totals={}
    for r in records.values():
        pid=r["profile"]
        if not p.valid(pid) or pid==owner or (pid!="default" and not (p.profile(pid)/"name").is_file()):continue
        seconds=max(0,min(86400,(r["end"] if r["end"] is not None else now)-r["start"]))
        totals[pid]=totals.get(pid,0)+seconds
    for pid,seconds in totals.items():
        if seconds<1:continue
        path=p.profile(pid)/"multiplayer.tsv";data=p.read(path).splitlines()[-999:]
        data.append(p.key(system,game)+"\t"+str(int(seconds))+"\t"+str(int(time.time())))
        p.atomic(path,"\n".join(data)+"\n")
def summary(pid=None):
    records=[]
    for line in p.read(p.profile(pid)/"multiplayer.tsv").splitlines():
        a=line.split("\t")
        if len(a)==3 and a[1].isdigit():records.append((a[0],int(a[1])))
    return len(records),sum(x[1] for x in records)
