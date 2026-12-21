#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Read only the app's composited frame timestamps, no SurfaceFlinger resets.
Open the trial on MuMu, enter battle, set ANDROID_SERIAL, run this script.
"""
import argparse, json, math, os, shlex, statistics, subprocess, time
from pathlib import Path
def command(*argv):
    return subprocess.check_output(['adb',*argv],timeout=4,text=True,errors='replace').strip()
def pct(d,k):
    return sorted(d)[int(math.ceil(k/100*len(d)))-1]
def report(stamps):
    delta=[(b-a)/1e6 for a,b in zip(stamps,stamps[1:])]
    assert len(delta)>5,"Insufficient frame timestamps, cannot infer frame rate"
    return dict(frames=len(stamps),duration_s=round(sum(delta)/1000.,3),
                presented_fps=round(1e3/statistics.mean(delta),3),
                p50_ms=round(pct(delta,50),3),p95_ms=round(pct(delta,95),3),p99_ms=round(pct(delta,99),3),
                max_ms=round(max(delta),3),intervals_over_25ms=sum(d>25. for d in delta),
                intervals_over_50ms=sum(d>50. for d in delta))
def run(seconds,dest,pkg='com.xenris.liquidwarsos.haoke.fjord',activity="FjordActivity"):
    if not os.environ.get("ANDROID_SERIAL"):raise ValueError("Choose the target device via ANDROID_SERIAL")
    system=command('shell','dumpsys SurfaceFlinger --list').splitlines()
    layers=[l for l in system if l.startswith("SurfaceView["+pkg+"/") and activity in l and "BLAST" in l]
    if len(layers)!=1:raise RuntimeError("Expected one matching SurfaceView: "+str(layers))
    def snapshot():
        lines=command('shell','dumpsys SurfaceFlinger --latency '+shlex.quote(layers[0])).splitlines()
        values=set()
        for line in lines[1:]:
            columns=line.strip().split()
            if len(columns)==3:
                n=int(columns[1])
                if 0<n<2**62:values.add(n)
        return values
    base=max(snapshot())
    start=time.monotonic()
    stamps=set()
    while True:
        elapsed=time.monotonic()-start
        if elapsed>=seconds:break
        time.sleep(min(.78,seconds-elapsed))
        stamps.update(n for n in snapshot() if n>base)
    stamps=sorted(stamps)
    meta=report(stamps)
    meta["activity"]=activity
    meta["source"]="SurfaceFlinger --latency, actualPresentTime (column 2), deduped, ns"
    meta["layer"]=layers[0]
    print(json.dumps(meta,ensure_ascii=False))
    meta["samples_ns"]=stamps
    Path(dest).write_text(json.dumps(meta,indent=1,ensure_ascii=False))
    return meta
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument("seconds",type=float)
    ap.add_argument("dest",type=Path)
    ap.add_argument("--activity",default="FjordActivity")
    cfg=ap.parse_args()
    run(cfg.seconds,cfg.dest,activity=cfg.activity)
