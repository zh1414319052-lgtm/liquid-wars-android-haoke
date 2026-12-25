# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the shipping simulation offline without altering the app or saved settings.
Run bash tools/fjord/build-native.sh, then python3 tools/shoals/league.py --out /tmp/seas.jsonl.
Each line is self-contained. Failures keep the command for reproduction.
"""
from pathlib import Path
import argparse, concurrent.futures as cf, hashlib, json, collections, time, subprocess as sp
ROOT=Path(__file__).resolve().parents[2]
EXE=ROOT/'build'/'fjord'/'shoals'
TABLE=ROOT/'art'/'source'/'shoals'/'basins.txt'
def charts():
 rows={}
 for text in TABLE.read_text().splitlines():
  if not text.strip() or text.startswith('#'):continue
  a=list(map(int,text.split('|')[0].split()))
  rows[a[0]]=a[1:]
 assert len(rows)==50 and collections.Counter(q[0]for q in rows.values())=={n:10 for n in range(2,7)}
 assert len(set(tuple(q[3:5]) for q in rows.values()))==50
 return rows
def tasks(kinds,seed,ids):
 rows=charts()
 for k in kinds:
  for n in ids:
   pref=rows[n][0]
   for count in (range(2,7) if k in ('round','rush','flip') else [6 if k in ('crowd','extreme') else pref]):
    if k in ('round','flip'): # Two full matches: switch seed, AI and starting seat.
     # A timer relic starts the three minutes again, so leave room for several.
     length=600000;mode='pilot'
     if k=='round':level=1;seat=0
     else:level=2;seat=(n*7+1)%count
    elif k=='rush':length=24000;mode='race';seat=0;level=1
    elif k=='crowd':length=14800;mode='pilot';seat=80+(n+2)%6;level=2
    elif k=='extreme':length=69000;mode='pilot';seat=180+(n+1)%6;level=2
    elif k=='quiet':length=66000;mode='pilot';seat=3100+n%count;level=0
    elif k=='gear':length=66000;mode='pilot';seat=2100+n%count;level=2
    elif k=='classic':length=66000;mode='pilot';seat=1100+n%count;level=1
    elif k=='replay':length=12500;mode='pilot';seat=0;level=1
    else:raise ValueError(k)
    actual=seed if k not in ('flip','extreme') else seed+count*13+n*181
    yield k,[n,count,actual,seat,level,length,mode]
def execute(req):
 k,args=req
 def run():
  proc=sp.run([str(EXE),*map(str,args)],capture_output=True,cwd=ROOT,text=True,timeout=360)
  if proc.returncode:raise RuntimeError((proc.returncode,proc.stderr.strip()[:600]))
  return json.loads(proc.stdout)
 value={'kind':k,'args':args}
 try:
  v=run()
  value.update(v)
  mass=[a[0] for a in v['forces']]
  assert len(mass)==args[1] and min(mass)>=0
  assert v['farthest']<=8,'arc count'
  if k=='replay':
   w=run()
   assert all(v[j]==w[j] for j in v if j!='cost'),'replay changed'
  if k not in ('crowd','rush','replay'):
   assert v['finish'] in (1,3) and v['winner']!=-1,'no result'
   expected=mass.index(max(mass)) if mass.count(max(mass))==1 else -2
   assert v['winner']==expected,'wrong winner'
   if v['finish']==1:assert sum(q>0 for q in mass)<=1,'premature'
   else:assert v['target']<=v['time']<v['target']+70,'timer'
  if k in ('quiet','classic'):assert not any(team[6]for team in v['forces']),'relic despite disabled'
  # Fleet.casts includes both the map tool and four active slots.
  for team in v['forces']:
   assert team[3]==team[6]+sum(team[7:]),'inconsistent cast totals'
   if k in ('quiet','gear'):assert sum(team[7:])==0,'spell despite disabled'
   if k=='quiet':assert team[2]==0,'pickup despite disabled'
  value['status']='PASS'
 except Exception as error:
  value.update(status='FAIL',error=repr(error))
 return value
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--out',type=Path,required=True)
 ap.add_argument('--workers',type=int,default=2)
 ap.add_argument('--kinds',nargs='+',default=['round','rush','crowd','quiet','gear','classic','replay'])
 ap.add_argument('--seed',type=int,default=21849)
 ap.add_argument('--maps',type=int,nargs='+',default=list(range(1,51)))
 args=ap.parse_args()
 jobs=list(tasks(args.kinds,args.seed,args.maps))
 bad=0
 start=time.monotonic()
 def version():return hashlib.sha256(EXE.read_bytes()).hexdigest()
 current=version()
 print(current,len(jobs),'cases',flush=True)
 args.out.parent.mkdir(exist_ok=True,parents=True)
 with args.out.open('w')as out,cf.ThreadPoolExecutor(args.workers)as pool:
  futures=[pool.submit(execute,j)for j in jobs]
  for i,f in enumerate(cf.as_completed(futures),1):
   v=f.result()
   if v['status']=='FAIL':
    bad+=1
    print('FAIL',v['kind'],v['args'],v['error'],flush=True)
   print(json.dumps(v,separators=(',',':'),ensure_ascii=False),file=out,flush=True)
   if i%20==0 or i==len(jobs):
    print(i,'of',len(jobs),v['kind'],round(time.monotonic()-start,1),'s;',bad,'failures',flush=True)
 if version()!=current:raise RuntimeError('Native test executable changed during the run')
 raise SystemExit(1 if bad else 0)
if __name__=='__main__':main()
