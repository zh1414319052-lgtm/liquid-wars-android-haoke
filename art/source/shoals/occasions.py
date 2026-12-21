# SPDX-License-Identifier: GPL-3.0-or-later
"""Replay the deployment, a six-side scrum and a player-cast freeze.
Camera coordinates and steps are reused by the in-game map inspection mode."""
from roster import *
import subprocess as sp,numpy as np
exe=ROOT/'build/fjord/shoals'
def replay(n,count,t,mode='frame',extra=0):
 return json.loads(sp.check_output([str(exe),str(n),str(count),'21849','0','1',str(t),mode,str(extra)],cwd=ROOT))
def scrum(s):
 # Locate the largest close contact at the six-player take, not the origin.
 v=np.asarray(s[s[63]::2],np.int64).astype(np.uint32)
 side=(v>>20)&7
 p=1200./s[16]
 xy=np.c_[v&1023,(v>>10)&1023]*p
 choices=[[600,360]]
 arcs=np.asarray(s[s[62]:s[63]],float).reshape(-1,8)
 if len(arcs):
  choices.append(np.median(arcs[:,:2],axis=0)/16.)
  choices.extend(arcs[::max(1,len(arcs)//10),:2]/16.)
 for t in range(6):choices.append(s[82+t*80:84+t*80])
 best=-1.e5
 for c in choices:
  c=np.array(c,float)
  for turn in range(5):
   near=(np.abs(xy-c)<[168.,74.]).all(axis=1)
   if not near.any():break
   c=.28*c+.72*np.mean(xy[near],axis=0)
   rank=np.bincount(side[near],minlength=6)
   score=sum(rank)+np.count_nonzero(rank>170)*280.-np.linalg.norm(c-[600,360])
   if score>best:best=score;pick=list(map(round,c))
 return pick
def build(r,spec):
 n=r['num'];folder=OUTPUT/r['tag']
 # Player arrival, with the normal formation and actual number of teams.
 count=r['sides']
 arrival=replay(n,count,1)
 spec['charge']=[1,arrival[82],arrival[83],188 if count>=4 else 162,0,count]
 group=json.loads((folder/'melee.json').read_text())
 xy=scrum(group)
 assert group[9]==spec['melee'][0]
 spec['crowd']=[group[9],*xy,164,(spec['melee']+[0])[4],6]
 # Use the same practice refill and ACTIVE action as a touch in the cabinet.
 pre=251;post=62
 frost=replay(n,6,pre,'frost',post)
 assert frost[9]==pre+post and frost[86]==0 and min(frost[166+i*80]for i in range(5))>0
 spec['frost']=[pre+post,600,360,764,0,6,pre]
 for token,record in [('charge',arrival),('crowd',group),('frost',frost)]:
  (folder/(token+'.json')).write_text(json.dumps(record,separators=(',',':')))
 print(n,count,frost[9],xy,flush=True)
if __name__=='__main__':
 file=HERE/'cues.json'
 scenes=json.loads(file.read_text())
 for r in selected():build(r,scenes[str(r['num'])])
 file.write_text(json.dumps(scenes,ensure_ascii=False,indent=1))
 publish()
