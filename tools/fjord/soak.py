#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""MuMu manual-invocation burn-in. Use a fresh QA install in the setup view.
ANDROID_SERIAL must name the QA guest. Test games affect only that trial's score.
This program never starts a different app, changes device settings or clears data.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import time
from present_times import command, report

def run(options):
    package='com.xenris.liquidwarsos.haoke.fjord'+('.lite' if options.lite else '')
    serial=os.getenv('ANDROID_SERIAL','')
    if not re.fullmatch(r'127\.0\.0\.1:[0-9]+',serial):
        raise ValueError('Select a MuMu test instance on localhost via ANDROID_SERIAL')
    out=options.out
    out.mkdir(parents=True,exist_ok=False)
    pid=command('shell','pidof',package+':fjord')
    assert pid.isdigit()
    def foreground():
        focus=next((x for x in command('shell','dumpsys','window').splitlines() if 'mCurrentFocus=' in x),'')
        if package+'/' not in focus or 'FjordActivity' not in focus or command('shell','pidof',package+':fjord')!=pid:
            raise RuntimeError('The trial no longer has focus or its PID changed')
    foreground()
    def game_log():
        lines=command('logcat','-d','--pid='+pid)
        if re.search('FATAL EXCEPTION|SCRIPT ERROR|SHADER ERROR|Fatal signal|JNI DETECTED ERROR|ERROR:',lines):
            raise RuntimeError('Game log contains errors')
        return [l for l in lines.splitlines() if 'Fjord · finish' in l]
    def tap(x,y):
        foreground()
        command('shell','input','tap',str(x),str(y))
    def capture(suffix):
        foreground()
        with (out/(suffix+'.png')).open('wb') as f:
            subprocess.run(['adb','exec-out','screencap','-p'],stdout=f,check=True,timeout=8)
    def memory():
        stats=command('shell','dumpsys','meminfo',pid)
        return {n:int(re.search(n+r':\s+(\d+)',stats)[1]) for n in ['TOTAL PSS','TOTAL RSS','Native Heap']}
    def last():
        all_lines=game_log()
        return all_lines[-1] if all_lines else ''
    layers=command('shell','dumpsys','SurfaceFlinger','--list').splitlines()
    surface=next(l for l in layers if 'FjordActivity' in l and l.startswith('SurfaceView['+package+'/') and 'BLAST' in l)
    def stamps():
        lines=command('shell','dumpsys SurfaceFlinger --latency '+shlex.quote(surface)).splitlines()
        times=set()
        for line in lines[1:]:
            fields=line.split()
            if len(fields)==3 and 0<int(fields[1])<2**62:times.add(int(fields[1]))
        return times
    # Player role, difficulty, ordinary visible screen taps after launch.
    ports=[(0,1,[(.44,1810,504),(6.38,2117,982),(7,81,990),(12,180,799)]),
           (1,0,[(.45,1808,500),(5.5,1545,380),(7.7,1814,504),(13.1,85,993),(16.3,85,997)]),
           (0,0,[(.27,1812,508),(.75,1336,994),(1.11,994,718),(6.43,2293,986),(6.91,1814,500),(7.27,2115,986),(14.95,1419,992)]),
           (1,1,[(.4,1807,504),(.81,1202,983),(1.14,987,712),(7.45,1808,504),(10.45,2291,986),(14.41,1407,979)]),
           (0,1,[(.32,1100,366),(6.6,83,981),(9.27,87,996),(9.7,1808,505),(14.65,2292,983)]),
           (1,2,[(.37,1799,496),(1.25,1198,984),(1.65,990,714),(7.42,1817,487),(10.04,1417,988)])]
    observations=[]
    start=time.monotonic()
    capture('initial')
    for i in range(options.rounds):
        role,tier,schedule=ports[i%len(ports)]
        tap([280,640][role],538)
        time.sleep(.16)
        tap([226,470,700][tier],730)
        time.sleep(.24)
        before=last()
        tap(363,900)
        base=time.monotonic()
        n=0
        history=set()
        seen=''
        while time.monotonic()-base<108.:
            t=time.monotonic()-base
            if n<len(schedule) and t>=schedule[n][0]:
                tap(*schedule[n][1:]);n+=1
            if t>=1 and t<16.9 and (not history or t>=next_frame):
                current=stamps()
                if not history:cut=max(current)
                history.update(current)
                next_frame=t+.81
            if t>12 and (not seen or t>=next_log):
                seen=last() or '-'
                if seen!='-' and seen!=before:break
                next_log=t+.57
            time.sleep(.055)
        if not seen or seen=='-' or seen==before:raise TimeoutError('No settlement by 108 s')
        foreground()
        time.sleep(.45)
        fields=re.search(r'finish ([\d.]+) cause ([\d.]+) time ([\d.]+) survivors ([\d.]+)/([\d.]+) gates ([\d.]+)',seen)
        if not fields:raise ValueError(seen)
        winner,reason,ms,ours,theirs,breaks=map(lambda v:int(float(v)),fields.groups())
        assert winner in (0,1) and reason in (1,2,3,4) and 0<ms<=90000 and ours+theirs==4800
        seq=sorted(s for s in history if s>cut)
        performance=report(seq)
        (out/('frames-%02d.json'%(i+1))).write_text(json.dumps(seq))
        row=dict(round=i+1,role=role,tier=tier,ms=ms,winner=winner,reason=reason,player=ours,rival=theirs,
                 breaks=breaks,memory_kb=memory(),timing=performance)
        observations.append(row)
        details=dict(process=pid,application=package,wall_s=round(time.monotonic()-start,2),
                     samples='SurfaceFlinger actualPresentTime during first 1-17s, meminfo after settlement',
                     rows=observations)
        (out/'series.json').write_text(json.dumps(details,indent=1))
        print(i+1,role,tier,ms,reason,round(performance['presented_fps'],2),row['memory_kb']['TOTAL PSS'],flush=True)
        if i==0 or i==options.rounds-1 or (i+1)%6==0:capture('end-%02d'%(i+1))
        command('shell','input','keyevent','4')
        time.sleep(.73)
    foreground()
    capture('finished')
    (out/'finish-events.log').write_text('\n'.join(game_log()))
    print('OK',pid,options.rounds,'rounds',details['wall_s'],'seconds')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--rounds',default=12,type=int)
    ap.add_argument('--lite',action='store_true')
    run(ap.parse_args())
