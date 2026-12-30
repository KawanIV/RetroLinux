#!/usr/bin/python3
"""Build-only quality check. Never runs on an installed console.
An optional same-machine baseline can gate a regression."""
import datetime,json,math,os,platform,subprocess,sys,tempfile
from pathlib import Path
out=Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as home:
    env={**os.environ,'HOME':home,'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
    r=subprocess.run([str(Path('./retrolinux-menu').resolve()),'--benchmark'],env=env,text=True,capture_output=True,timeout=90,check=True)
    benchmark=json.loads(r.stdout)
cpu=next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),platform.machine())
host={'architecture':platform.machine(),'cpu':cpu,'logical_cpus':os.cpu_count(),'renderer':'SDL dummy','compiler':os.environ.get('CXX','g++')}
errors=[]
for k in ('mean_ms','p95_ms','max_ms','animation_p95_ms'):
    v=benchmark.get(k)
    if type(v) not in (int,float) or not math.isfinite(v) or v<=0:errors.append('Invalid benchmark metric '+k)
if not errors:benchmark['render_throughput_fps']=round(1000/benchmark['mean_ms'],2)
baseline=os.environ.get('RETROLINUX_QUALITY_BASELINE')
comparable=False
if baseline:
    old=json.loads(Path(baseline).read_text());comparable=old.get('host')==host
    prev=old.get('benchmark',old)
    for key in ('p95_ms','animation_p95_ms'):
        if comparable and isinstance(prev.get(key),(int,float)) and prev[key]>0 and isinstance(benchmark.get(key),(int,float)) and benchmark[key]>prev[key]*1.25+2:
            errors.append('Regression '+key+' > 25% + 2 ms')
out.write_text(json.dumps({'release':'R13.1','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'benchmark':benchmark,'baseline_provided':bool(baseline),'baseline_comparable':comparable,'host':host,'passed':not errors,'errors':errors,'note':'SDL dummy, not an emulator or physical monitor benchmark.'},indent=2)+'\n')
if errors:raise SystemExit('; '.join(errors))
