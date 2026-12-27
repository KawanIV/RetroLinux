#!/usr/bin/python3
"""Build-only quality check. Never runs on an installed console.
An optional same-machine baseline can gate a regression."""
import datetime,json,math,os,subprocess,sys,tempfile
from pathlib import Path
out=Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as home:
    env={**os.environ,'HOME':home,'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
    r=subprocess.run([str(Path('./retrolinux-menu').resolve()),'--benchmark'],env=env,text=True,capture_output=True,timeout=90,check=True)
    benchmark=json.loads(r.stdout)
errors=[]
for k in ('mean_ms','p95_ms','max_ms','animation_p95_ms'):
    v=benchmark.get(k)
    if type(v) not in (int,float) or not math.isfinite(v) or v<=0:errors.append('Invalid benchmark metric '+k)
if not errors:benchmark['render_throughput_fps']=round(1000/benchmark['mean_ms'],2)
baseline=os.environ.get('RETROLINUX_QUALITY_BASELINE')
if baseline:
    prev=json.loads(Path(baseline).read_text());prev=prev.get('benchmark',prev)
    for key in ('p95_ms','animation_p95_ms'):
        if isinstance(prev.get(key),(int,float)) and prev[key]>0 and isinstance(benchmark.get(key),(int,float)) and benchmark[key]>prev[key]*1.25+2:
            errors.append('Regression '+key+' > 25% + 2 ms')
out.write_text(json.dumps({'release':'R12.4','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'benchmark':benchmark,'baseline_provided':bool(baseline),'passed':not errors,'errors':errors,'note':'SDL dummy, not an emulator or physical monitor benchmark.'},indent=2)+'\n')
if errors:raise SystemExit('; '.join(errors))
