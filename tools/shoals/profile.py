#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Alternating CPU-time comparison of two native test builds on the same Mac.
Use ./tools/fjord/build-native.sh and save build/fjord/shoals after each
build. Rules and checksum over visible records AND trail texture must match.
Use --all for a frame-by-frame comparison on fifty boards.
"""
from pathlib import Path
import argparse,subprocess as sp,json,statistics as stats,hashlib
ROOT=Path(__file__).resolve().parents[2]
def collect(exe,settings,mode,seed):
 chart,teams,options,frames=settings
 p=sp.run([exe,*map(str,[chart,teams,seed,options,1,frames,mode])],cwd=ROOT,
          check=True,capture_output=True,text=True)
 fields=p.stdout.strip().split()
 r={}
 for i in range(0,14,2):r[fields[i]]=int(fields[i+1])
 for i in range(14,len(fields),3):r[fields[i]]=[int(v) for v in fields[i+1:i+3]]
 assert all(k in r for k in ('frames','elapsed_ms','rules','frame_check','facts_us','pixels_us','step_us')),fields
 return r
def compare(inputs,case,rounds,method,seed):
 runs=[[],[]]
 for j in range(rounds):
  for i in [j%2,1-j%2]:
   x=collect(inputs[i],case,method,seed)
   if runs[0]:
    for name,value in x.items():
     if name.endswith('_us'):continue
     if value!=runs[0][0][name]:raise RuntimeError((case,name,runs[0][0][name],value))
   runs[i].append(x)
 data={k:v for k,v in x.items() if not k.endswith('_us')}
 for k in ['step_us','facts_us','pixels_us']:
  data[k]=[[stats.median(t[k][j] for t in q)for j in range(2)] for q in runs]
 print(case,'match',data['frame_check'],'paint median/p95 CPU µs',data['pixels_us'],flush=True)
 return dict(case=case,**data)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('old',type=Path)
 p.add_argument('new',type=Path)
 p.add_argument('dest',type=Path)
 p.add_argument('--all',action='store_true')
 p.add_argument('--rounds',type=int)
 p.add_argument('--seed',type=int,default=21849)
 a=p.parse_args()
 exes=[q.resolve() for q in (a.old,a.new)]
 cases=[(50,2,0,540),(2,4,0,540),(50,6,0,540),(44,6,380,260),(50,6,80,260)]
 if a.all:
  cases=[(i,2+(i-1)%5,(i%2)*1000+i%3*10,201+i)for i in range(1,51)]+cases
 rounds=a.rounds or (1 if a.all else 3)
 out=dict(sha256=[hashlib.sha256(e.read_bytes()).hexdigest()for e in exes],kind='audit' if a.all else 'profile',rounds=rounds,seed=a.seed,cases=[])
 for c in cases:out['cases'].append(compare(exes,c,rounds,out['kind'],a.seed))
 a.dest.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
