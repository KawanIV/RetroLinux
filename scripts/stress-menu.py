#!/usr/bin/env python3
"""Repeated independent SDL smoke tests; bounded, never runs on the console."""
import argparse,json,os,resource,statistics,subprocess,tempfile,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('--iterations',type=int,default=20);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if not 1<=a.iterations<=200:p.error('iterations 1..200')
times=[];errors=[];benchmarks=[]
with tempfile.TemporaryDirectory(prefix='rl-stress-') as home:
    env={**os.environ,'HOME':home,'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
    for n in range(a.iterations):
        start=time.monotonic()
        try:
            result=subprocess.run([str(a.binary.resolve()),'--smoke-test'],env=env,capture_output=True,text=True,timeout=60)
            if result.returncode:errors.append({'iteration':n,'returncode':result.returncode,'stderr':result.stderr[-4000:]})
        except subprocess.TimeoutExpired:errors.append({'iteration':n,'timeout':True})
        times.append(round(time.monotonic()-start,3))
        if errors:break
    if not errors:
        for _ in range(3):
            try:
                result=subprocess.run([str(a.binary.resolve()),'--benchmark'],env=env,capture_output=True,text=True,timeout=90,check=True)
                benchmarks.append(json.loads(result.stdout))
            except (subprocess.SubprocessError,ValueError) as exc:errors.append({'benchmark':type(exc).__name__});break
out={'iterations':len(times),'requested_iterations':a.iterations,'median_seconds':statistics.median(times) if times else None,'max_seconds':max(times,default=None),'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'benchmarks':benchmarks,'errors':errors,'passed':not errors}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n')
if errors:raise SystemExit('Stress test failed: '+str(errors[0]))
