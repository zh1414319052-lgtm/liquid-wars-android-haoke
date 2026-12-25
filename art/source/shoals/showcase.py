# SPDX-License-Identifier: GPL-3.0-or-later
"""Pick real battle moments on the wide charts: a step count and a place, never
a picture. Preference goes to close contact with a terrace in the frame.
  build/mapvenv/bin/python art/source/shoals/showcase.py [numbers]"""
import sys,json,hashlib,subprocess as sp
import numpy as np
from pathlib import Path
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import roster
from realm_constants import SE,PAD,Q
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];TERRA=ROOT/'build/terra';EXE=ROOT/'build/fjord/shoals';RULES=TERRA/'rules'
END=2600
def run(n,count,length,mode,extra=0):
    return sp.run([str(EXE),str(n),str(count),'21849','0','1',str(length),mode,str(extra)],cwd=ROOT,capture_output=True,check=True).stdout
def cells(s,W):
    v=np.asarray(s[s[63]:],np.int64).astype(np.uint32);a,b=v[::2],v[1::2];k=W/s[16]
    return np.c_[(a&1023)|(((b>>25)&3)<<10),((a>>10)&1023)|(((b>>27)&1)<<10)]*k,(a>>20)&7
class Chart:
    def __init__(s,n):
        s.n=n;s.rec=json.loads((TERRA/f'wide{n:02d}.json').read_text());s.W,s.H=s.rec['size'];f=np.load(TERRA/f'wide{n:02d}.npz');s.z=None
        for key in('z','height','walk'):
            if key in f:s.z=f[key];break
        s.k=s.z.shape[1]/s.W if s.z is not None else 1
    def relief(s,c,span):
        if s.z is None:return 0
        w,h=span*2.2/2,span/SE/2;x0,x1=[int(np.clip(v,0,s.W-1)*s.k) for v in(c[0]-w,c[0]+w)];y0,y1=[int(np.clip(v,0,s.H-1)*s.k) for v in(c[1]-h,c[1]+h)]
        p=s.z[y0:y1+1:3,x0:x1+1:3];return float(min(.5,np.mean(p>20)))*2*float(min(.5,np.mean(p<8)))*2 if p.size else 0
    def best(s,scene,n,span):
        xy,side=cells(scene,s.W);w,h=span*1.02,span/SE*.44;arcs=np.asarray(scene[scene[62]:scene[63]],float).reshape(-1,8);pick=None
        starts=[a[:2]/16 for a in arcs[::max(1,len(arcs)//8)]]+[np.array(scene[82+t*80:84+t*80],float) for t in range(n)]
        for c in starts:
            for _ in range(4):
                near=(np.abs(xy-c)<[w,h]).all(axis=1)
                if near.sum()<30:break
                c=.25*c+.75*xy[near].mean(axis=0)
            near=(np.abs(xy-c)<[w,h]).all(axis=1);seen=np.bincount(side[near],minlength=n)[:n];top=np.sort(seen)[::-1]
            front=((np.abs(arcs[:,:2]/16-c)<[w,h]).all(axis=1)&(arcs[:,6]!=0)).sum() if len(arcs) else 0
            v=min(900,top[1])*1.1+.25*min(2600,near.sum())+260*np.count_nonzero(seen>140)*(n>2)+min(40,front)*6+520*s.relief(c,span)
            if pick is None or v>pick[0]:pick=(float(v),[int(round(q)) for q in c],[int(q) for q in seen])
        return pick
def choose(n):
    ch=Chart(n);r=roster.ROWS[n];out={};note=[]
    for count in sorted({2,6,r['sides']}):
        top=None
        for route in(0,1):
            for line in run(n,count,END,'sweep',route).splitlines():
                q=json.loads(line);tick,s=q[0],q[1:]
                if s[1]!=-1 or min(s[64+i*80] for i in range(count))<200 or (tick-404)%96:continue
                span=190 if count==2 else 250;b=ch.best(s,count,span)
                if b and (top is None or b[0]>top[0]):top=(*b,tick,route)
        v,c,seen,tick,route=top;note.append((count,tick,round(v),seen))
        if count==2:out['duel']=[tick,*c,190,route]
        if count==6:out['melee']=[tick,ch.W//2,ch.H//2,764,route];out['crowd']=[tick,*c,250,route,6]
        if count==r['sides']:out['lobby']=[tick,*c,215 if count==2 else 265,route]
    a=json.loads(run(n,r['sides'],1,'frame'));out['charge']=[1,a[82],a[83],240,0,r['sides']]
    pre,post=251,62;f=json.loads(run(n,6,pre,'frost',post));assert f[9]==pre+post,(n,f[9])
    out['frost']=[pre+post,ch.W//2,ch.H//2,764,0,6,pre];out['bin']=hashlib.sha256((RULES/f'bay{n:02}.bin').read_bytes()).hexdigest()
    return n,out,note
if __name__=='__main__':
    ids=[int(a) for a in sys.argv[1:] if a.isdigit()] or list(range(1,51));fp=HERE/'cues_wide.json';data=json.loads(fp.read_text()) if fp.exists() else {}
    with ProcessPoolExecutor(5,mp_context=mp.get_context('fork')) as ex:
        for n,out,note in ex.map(choose,ids):
            data[str(n)]=out;print(n,r'%s'%note,out['lobby'],flush=True)
    fp.write_text(json.dumps({k:data[k] for k in sorted(data,key=int)},ensure_ascii=False,indent=1))
