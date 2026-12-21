# SPDX-License-Identifier: GPL-3.0-or-later
"""Choose a real contact front for each live preview.
No model or lighting is changed by the selection. Save a step count and
orthographic location, not a picture or a replay in the app."""
from roster import *
import subprocess as sp, numpy as np, hashlib
def frames(k,n,end=1524,route=0):
 exe=ROOT/'build/fjord/shoals'
 result=sp.Popen([str(exe),str(k),str(n),'21849','0','1',str(end),'sweep',str(route)],stdout=sp.PIPE,cwd=ROOT)
 for line in result.stdout:
  record=json.loads(line)
  yield record[0],record[1:]
 if result.wait()!=0:raise RuntimeError((k,n))
def choose(r):
 k=r['num'];work=OUTPUT/r['tag']
 # The agreed circuit is already framed. Preserve the original take.
 selected={};info={}
 for n in sorted({2,6,r['sides']}):
  best=-1.e8
  for route in [0,1]:
   for tick,s in frames(k,n,route=route):
    if s[1]!=-1 or s[8]!=0:continue
    if tick<404:continue
    scores=np.array([s[64+i*80] for i in range(n)],float)
    if np.min(scores)<252:continue
    close=np.asarray(s[s[62]:s[63]],'i').reshape((-1,8))
    near=close[(close[:,6]>=0)&(close[:,5]<185)]
    if len(near):
     c=np.array([600.,360.])
     xy=np.asarray(near[:,:2])/16.
     good=np.abs(xy-c)<[139,80]
     here=xy[good.all(axis=1)]
     if len(here):c=.85*np.median(here,axis=0)+.15*c
     else:c=np.median(xy,axis=0)
     for _ in range(2):
      d=xy[np.sum(((xy-c)/[99.,43.])**2,axis=1)<1.]
      if len(d):c=.81*np.mean(d,axis=0)+.19*c
     c=np.clip(c,[197.,102.],[1003.,618.])
    else:c=np.array([600.,360.])
    x,y=map(round,c)
    words=np.asarray(s[s[63]::2],np.int64).astype(np.uint32)
    side=(words>>20)&7
    pitch=1200./s[16]
    pos=np.c_[words&1023,(words>>10)&1023]*pitch
    xy=pos-c
    view=(np.abs(xy)<[132,56]).all(axis=1)
    seen=np.bincount(side[view],minlength=n)
    settled=(np.abs(xy)<[96,44]).all(axis=1)
    mass=np.count_nonzero(view)
    kept=np.count_nonzero(settled)
    joined=min(len(near),116)
    chains=np.sum(near[:,6]>0)
    if n==2:
     value=min(570,min(seen))*.85+min(1550,mass)*.28+min(970,kept)*.15+min(chains,16)*3.+joined*1.3
     value-=np.linalg.norm(c-[600,360])*.91+.12*abs(seen[0]-seen[1])
     # An actual uninterrupted relay and a visible front matter more
     # than extra spectators behind the line.
     on_screen=(np.abs(close[:,:2]/16.-c)<[108.,47.]).all(axis=1)
     headroom=close[on_screen&(close[:,5]<216)]
     links=np.count_nonzero(headroom[:,6]>0)
     source=np.count_nonzero(headroom[:,6]<-1)
     value+=min(5,links)*53.+min(12,source)*8.+(125. if links else .0)
     if min(seen)<350:value-=320
    else:
     value=np.count_nonzero(seen>140)*66.+np.count_nonzero(seen>25)*32.+min(mass,2600)*.034+min(65,chains)*1.32+joined*.67
     value+=min(9,chains)*6.
     value-=np.std(scores)*.27+np.linalg.norm(c-[600.,360.])*.27
    value-=abs(tick-788)*.125
    if k==50:value+=(1.e5 if tick==788 else .0)
    if value>best:
     best=value
     best_record=(tick,s,x,y,int(chains),int(len(near)),int(mass),seen.tolist(),route)
   if k==50 or (best_record[4]>0 and best_record[6]>=1050):break
  tick,s,x,y,chain,linked,mass,seen,way=best_record
  if k==50:x=600;y=360
  if n in (2,6):
   tag='duel' if n==2 else 'melee'
   selected[tag]=[tick,x,y,124,way] if n==2 else [tick,600,360,764,way]
   (work/(tag+'.json')).write_text(json.dumps(s,separators=(',',':')))
  if n==r['sides']:selected['lobby']=[tick,x,y,124 if n==2 else 161,way]
  info[n]=[tick,chain,linked,mass,seen,way]
 selected['bin']=hashlib.sha256((RULES/f'bay{k:02}.bin').read_bytes()).hexdigest()
 print(r['tag'],r['name'],str(info),flush=True)
 from occasions import build
 build(r,selected)
 return selected
if __name__=='__main__':
 fp=HERE/'cues.json'
 data=json.loads(fp.read_text())if fp.exists()else{}
 for r in selected():
  data[str(r['num'])]=choose(r)
  fp.write_text(json.dumps(data,ensure_ascii=False,indent=1))
 publish()
