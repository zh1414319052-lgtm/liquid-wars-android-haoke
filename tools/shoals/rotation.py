#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Additional symmetric AI matches. Move the human pilot through the
physical starts without changing opponents' difficulty, seed or mass.
Outputs samples for review, never a hard balancing target.
"""
import json, sys, statistics, hashlib, collections, csv
from pathlib import Path
import league as sim
def request(chart,count,seed,seat):
 return ('rotation',[chart,count,seed,seat,1,250000,'pilot'])
def schedule():
 preferred=sim.charts()
 for n in range(1,51):
  cases=24 if n in [2,13,18,50] else 5
  for j in range(cases):
   for seat in range(2):yield request(n,2,912133+227*j+197*n,seat)
  if preferred[n][0]==6:
   for j in range(3):
    for seat in range(6):yield request(n,6,31373+j*587+n*17,seat)
def duel_set(charts,seeds,base):
 # A fresh series of seed pairs for charts picked out by a previous run.
 for n in charts:
  for j in range(seeds):
   for seat in range(2):yield request(n,2,base+397*j+1297*n,seat)
def review(rows,dest):
 data=collections.defaultdict(list)
 for v in rows:
  if v['status']!='PASS':raise ValueError(str(v))
  data[v['id'],v['teams']].append(v)
 out=[['map','sides','runs','autopilot_wins','draws','seconds_min','seconds_median','seconds_max','played_under_10s','timeout','winning_physical_seat_counts']]
 for (n,count),cases in sorted(data.items()):
  times=[x['time']*.001 for x in cases]
  wins=collections.Counter((x['seat']+x['winner'])%count for x in cases if x['winner']>=0)
  out.append([n,count,len(cases),sum(x['winner']==0 for x in cases),sum(x['winner']==-2 for x in cases),round(min(times),3),round(statistics.median(times),3),round(max(times),3),sum(t<10 for t in times),sum(x['finish']==3 for x in cases),' '.join(str(wins[i])for i in range(count))])
 with dest.open('w',newline='')as fp:csv.writer(fp).writerows(out)
def main():
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('prefix',type=Path)
 parser.add_argument('--duel',type=int,nargs='+',choices=range(1,51))
 parser.add_argument('--seeds',type=int,default=160)
 parser.add_argument('--base',type=int,default=3170521)
 args=parser.parse_args();prefix=args.prefix;raw=prefix.with_suffix('.jsonl')
 jobs=list(duel_set(args.duel,args.seeds,args.base) if args.duel else schedule());program=hashlib.sha256(sim.EXE.read_bytes()).hexdigest()
 done=[]
 print(program,len(jobs),flush=True)
 with raw.open('x') as fp:
  for task in jobs:
   v=sim.execute(task)
   print(json.dumps(v,separators=(',',':')),file=fp,flush=True);done.append(v)
   if len(done)%50==0:print(len(done),'of',len(jobs),flush=True)
 if hashlib.sha256(sim.EXE.read_bytes()).hexdigest()!=program:raise RuntimeError('Program changed during run')
 review(done,prefix.with_suffix('.csv'))
 print(len(done),'completed',flush=True)
if __name__=='__main__':main()
