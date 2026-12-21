#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Inspect results from league.py/rotation.py. No game or device is started.
Each file records the decoded event totals and the final state checksum.
The CPU cost is not a phone speed measurement. Comparisons exclude only cost.
"""
from pathlib import Path
import argparse,collections,hashlib,json,statistics
import league,rotation

def require(value,text):
 if not value:raise ValueError(text)
def signature(name,args):return (name,*args)
def read(file):
 ret={}
 for ln,s in enumerate(file.read_text().splitlines(),1):
  a=json.loads(s)
  key=signature(a['kind'],a['args'])
  require(a['status']=='PASS' and key not in ret,(file,ln,a['status']))
  require(a['id']==a['args'][0] and a['teams']==a['args'][1] and a['seed']==a['args'][2],key)
  ret[key]={k:v for k,v in a.items() if k!='cost'}
 return ret
def population(x):
 a=[v['time']*.001 for v in x]
 return [round(j,3)for j in [min(a),statistics.median(a),max(a)]]
def inspect(group):
 x=list(group)
 result=dict(cases=len(x),maps=len(set(a['id']for a in x)),seconds=population(x),eliminations=sum(a['finish']==1 for a in x),
             timed=sum(a['finish']==3 for a in x),under10=sum(a['time']<10000 for a in x),draws=sum(a['winner']==-2 for a in x),
             grabs=sum(t[2]for a in x for t in a['forces']),actives=[sum(t[j]for a in x for t in a['forces']) for j in range(7,11)],
             relics=sum(t[6]for a in x for t in a['forces']),links=sum(a['links']for a in x),max_arc=max(a['farthest']for a in x))
 if len({a['teams']for a in x})==1:
  count=x[0]['teams']
  wins=collections.Counter((a['seat']+a['winner'])%count for a in x if a['winner']>=0)
  result.update(teams=count,physical_wins=[wins[q]for q in range(count)],pilot_wins=sum(a['winner']==0 for a in x))
 return result
def digest(content):
 return hashlib.sha256(json.dumps(content,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def overview(data):
 return dict(records=len(data),without_cpu_time=digest([data[k] for k in sorted(data)]))
def review(args):
 runs=read(args.league)
 kinds='round flip rush crowd quiet gear classic replay extreme'.split()
 catalogue=league.tasks(kinds,21849,range(1,51))
 require(set(runs)=={signature(k,x)for k,x in catalogue},'incomplete league')
 ret=overview(runs)
 ret['groups']={kind:inspect(v for v in runs.values()if v['kind']==kind) for kind in kinds}
 ret['normal_and_hard']=inspect(v for v in runs.values() if v['kind'] in ('round','flip'))
 if args.compare:
  base=read(args.compare)
  changed=[k for k in set(base)|set(runs) if base.get(k)!=runs.get(k)]
  require(not changed,('different results',len(changed),changed[:5]))
  ret['same_before_camera_change']=len(runs)
 for key,file,schedule in [('rotation',args.rotation,rotation.schedule()),('fresh_duels',args.duels,rotation.duel_set([50,2,13,18,1],160,3170521))]:
  if not file:continue
  rows=read(file)
  require(set(rows)=={signature(k,x) for k,x in schedule},('missing trials',key))
  groups=collections.defaultdict(list)
  for a in rows.values():groups[str(a['id'] if key=='fresh_duels' else a['teams'])].append(a)
  ret[key]=dict(**overview(rows),groups={k:inspect(v)for k,v in sorted(groups.items())})
 return ret
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('league',type=Path)
 p.add_argument('--compare',type=Path)
 p.add_argument('--rotation',type=Path)
 p.add_argument('--duels',type=Path)
 p.add_argument('--out',type=Path)
 a=p.parse_args()
 d=review(a)
 result=json.dumps(d,indent=2)+'\n'
 if a.out:a.out.write_text(result)
 else:print(result)
