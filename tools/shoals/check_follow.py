#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare live squad visibility at identical steps on horizontal mobile screens."""
from pathlib import Path
import sys,json,hashlib,subprocess as sp
from collections import Counter
import league
def summarize(jobs):
 count=sum(a['frames']for a in jobs)
 result={'steps':count,'seconds_per_step':.07,'dispersed':sum(a['split']for a in jobs),'samples_on_wire':sum(a['packets']for a in jobs),'cases':len(jobs),'after_measure':sum(a['after_measure'] for a in jobs),'vanished':sum(a['vanished'] for a in jobs)}
 for name in ('centroid','cluster'):
  visible,total,portion,thin,travel,snap=[sum(a[name][i]for a in jobs)for i in range(6)]
  result[name]={'mean_share':round(portion/count,6),'below_10_percent':thin,'travel_heights':round(travel,3),'fast_pan_steps':snap}
 return result
def main():
 out=Path(sys.argv[1]);binary=Path(sys.argv[2]).absolute()if len(sys.argv)>2 else league.EXE
 cases=league.charts()
 fingerprint=hashlib.sha256(binary.read_bytes()).hexdigest()
 jobs=[]
 for n in ([1,2,3,20,37,50]+[i for i in cases if i not in [1,2,3,20,37,50]]):
  for i in range(2):
   count=cases[n][0]if not i else 6
   cmd=[str(binary),str(n),str(count),str([21849,15113+n*257][i]),str((n*i)%count),'1','35000','follow']
   jobs.append(json.loads(sp.check_output(cmd,cwd=league.ROOT,timeout=120)))
  if len(jobs)%10==0:print('tested',len(jobs),summarize(jobs),flush=True)
 assert fingerprint==hashlib.sha256(binary.read_bytes()).hexdigest()
 data=summarize(jobs)
 data['executable']=fingerprint
 data['cases_by_chart']=jobs
 out.write_text(json.dumps(data,indent=1)+'\n')
 assert data['cluster']['mean_share']>data['centroid']['mean_share']
 assert data['cluster']['below_10_percent']<data['centroid']['below_10_percent']
if __name__=='__main__':main()
