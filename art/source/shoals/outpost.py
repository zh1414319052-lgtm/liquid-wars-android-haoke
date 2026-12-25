# SPDX-License-Identifier: GPL-3.0-or-later
"""Seats, goals and the native file for the wide charts. Every distance is a
walked distance over the ramps, never a straight line through a cliff."""
import sys,json,math,struct
import numpy as np
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import relief
from relief import STEP,Q
G=10
def graph(free,z):
    room=nd.distance_transform_edt(free)*Q;k=G//Q
    r=room[::k,::k];hh,ww=r.shape;zz=z[::k,::k];ok=r>12
    ids=np.arange(hh*ww).reshape(hh,ww);A=[];B=[];C=[]
    for dx,dy in ((1,0),(0,1),(1,1),(-1,1),(2,1),(1,2),(-1,2),(-2,1)):
        ya,yb=slice(0,hh-dy),slice(dy,hh);xa,xb=(slice(0,ww-dx),slice(dx,ww)) if dx>=0 else (slice(-dx,ww),slice(0,ww+dx))
        m=ok[ya,xa]&ok[yb,xb]
        if abs(dx)+dy>1:
            m&=ok[ya,xb]&ok[yb,xa]
        rise=np.abs(zz[ya,xa]-zz[yb,xb]);L=math.hypot(dx,dy)*G
        A.append(ids[ya,xa][m]);B.append(ids[yb,xb][m]);C.append((L+rise*.6)[m])
    A,B,C=map(np.concatenate,(A,B,C));N=hh*ww
    return csr_matrix((np.r_[C,C],(np.r_[A,B],np.r_[B,A])),shape=(N,N)),r,zz,ww
def spread(D,cand,room,count,need):
    """Indices of well spread candidates by walked distance."""
def place(n,row,g,z,wall):
    rng=np.random.default_rng(9000+n)
    free=~wall;M,room,zz,ww=graph(free,z);hh=room.shape[0]
    xy=lambda i:(i%ww*G,i//ww*G)
    lab,_=nd.label(room>12);main=np.bincount(lab[lab>0]).argmax()
    k=int(56/G)|1;level=nd.maximum_filter(zz,k)-nd.minimum_filter(zz,k)<4
    want=(lab==main)&(room>=33)&level;pool=np.where(want.ravel())[0]
    # Thin the pool to an even spread before measuring all routes.
    order=rng.permutation(len(pool));P=np.array([xy(i) for i in pool])[order];pool=pool[order];keep=[];gap=44 if g.W*g.H>1 else 0
    for i in range(len(pool)):
        if not keep or np.min(np.hypot(*(P[keep]-P[i]).T))>=gap:keep.append(i)
    c=pool[keep];X=P[keep].astype(float);D=dijkstra(M,indices=c)[:,c];rm=room.ravel()[c];lv=zz.ravel()[c]/STEP
    fin=np.isfinite(D[0]) if np.isfinite(D[0]).sum()>len(c)/2 else np.isfinite(D[len(c)//2])
    c,X,rm,lv,D=c[fin],X[fin],rm[fin],lv[fin],D[np.ix_(fin,fin)];K=len(c)
    span=np.percentile(D,97)
    # The heart: roomy, easy to reach from everywhere, near the middle.
    mean=D.mean(1)/D.mean();far=D.max(1)/D.max(1).mean()
    off=np.hypot((X[:,0]-g.cx)/g.W,(X[:,1]-g.cy)/g.H)
    hs=mean*1.1+far*.7+off*2.4-np.minimum(rm,95)*.0055
    def solve(count,d0,rounds=10):
        # Everyone starts the same walk away from the heart. Only seats that
        # lie on one band of equal distance are compared with each other.
        best=(-1e9,None)
        bands=[(r0,wide) for wide in (16,30,48,58,110) for r0 in np.linspace(span*.27,span*.60,14)]
        for at,(r0,wide) in enumerate(bands):
            if best[1] is not None and at%14==0 and best[2]>=min(span*.50,620 if count<4 else 470-(count-4)*50):break
            ring=np.where((np.abs(d0-r0)<wide)&(rm>=41))[0]
            if len(ring)<count:continue
            Dr=D[np.ix_(ring,ring)];dr=d0[ring];C=np.hypot(*(X[ring][:,None]-X[ring][None]).transpose(2,0,1))
            def worth(s):
                m=Dr[np.ix_(s,s)]+np.eye(count)*1e9;near=m.min(1);e=dr[list(s)];crow=C[np.ix_(s,s)]+np.eye(count)*1e9
                return min(near.min(),span*.72)*1.2+min(near.mean(),span*.75)*.35-np.ptp(e)*1.6-np.ptp(near)*.55-abs(e.mean()-span*.40)*.22-max(0,300-crow.min())*4-max(0,350-near.min())*2.5-max(0,np.ptp(e)-.11*e.mean())*7
            for t in range(rounds):
                s=[int(rng.integers(len(ring)))]
                while len(s)<count:
                    w=np.min(Dr[s],0)*rng.uniform(.8,1.,len(ring));w[s]=-1;s.append(int(w.argmax()))
                s=np.array(s);v=worth(s)
                for sweep in range(4):
                    moved=False
                    for i in range(count):
                        for q in np.argsort(Dr[s[i]])[1:22]:
                            if q in s:continue
                            u=s.copy();u[i]=q;w=worth(u)
                            if w>v+1e-6:s,v,moved=u,w,True
                    if not moved:break
                if v>best[0]:best=(v,ring[s].copy(),float((Dr[np.ix_(s,s)]+np.eye(count)*1e9).min()))
        s=best[1]
        ang=np.mod(np.arctan2(X[s][:,1]-g.cy,X[s][:,0]-g.cx)+math.pi+.45,math.tau);return s[np.argsort(ang)],best[0]
    # A few places could be the heart. Keep the one that seats six best.
    tries=[]
    for i in np.argsort(hs):
        if hs[i]>hs.min()+.55 or len(tries)>=6:break
        if all(np.hypot(*(X[i]-X[j]))>130 for j in tries):tries.append(int(i))
    def grade(i):
        try:return solve(6,D[i],3)[1]+solve(4,D[i],2)[1]*.4-620*(hs[i]-hs.min())
        except TypeError:return -1e9
    heart=max(tries,key=grade);d0=D[heart]
    seats={k:solve(k,d0)[0] for k in range(2,7)}
    everyone=np.unique(np.concatenate(list(seats.values())))
    seatgap=np.hypot(*(X[:,None]-X[everyone][None]).transpose(2,0,1)).min(1)
    used=[heart]
    def pick(score,apart,clear):
        q=np.hypot(*(X[:,None]-X[used][None]).transpose(2,0,1)).min(1)
        s=score.copy();s[(q<apart)|(seatgap<clear)]=-1e9
        if s.max()<-1e8:s=score.copy()-np.maximum(0,apart-q)*9-np.maximum(0,clear-seatgap)*9
        i=int(s.argmax());used.append(i);return i
    def pair(score,apart,clear,part):
        # Two of a kind, both the same walk from the heart, well apart.
        a=pick(score,apart,clear)
        b=pick(score-np.abs(d0-d0[a])*1.2+np.minimum(D[a],span*part)*.9,apart,clear);return a,b
    rmc=np.minimum(rm,78)
    A,B=pair(-np.abs(d0-span*.30)*.8+rmc*2.2+np.minimum(lv,2)*95+rng.uniform(0,24,K),230,150,.62)
    ta,tb=pair(-np.abs(d0-span*.17)*.8+np.minimum(rm,64)*1.6+rng.uniform(0,30,K),170,150,.40)
    ca,cb=pair(-np.abs(d0-span*.24)*.7+rmc+np.minimum(lv,1)*30+rng.uniform(0,30,K),150,125,.5)
    pts=[X[i].astype(int).tolist() for i in (heart,A,B,ta,tb,ca,cb)]
    # The monument stands on solid ground that nobody can walk on.
    solid=nd.distance_transform_edt(wall)*Q;yy,xx=np.mgrid[:wall.shape[0],:wall.shape[1]]*Q
    e=np.minimum(np.minimum(xx,g.W-xx),np.minimum(yy,g.H-yy));s=np.minimum(solid,46)*5-np.hypot(xx-g.cx,yy-g.cy)*.16-(e<60)*900
    k=int(s.argmax());pts.append([int(xx.ravel()[k]),int(yy.ravel()[k])])
    sites={}
    for m,s in seats.items():
        Ds=dijkstra(M,indices=c[s]);sup=[]
        dh=dijkstra(M,indices=c[heart])
        for i in range(m):
            v=(Ds[i]>78)&(Ds[i]<150)&(room.ravel()>=22);ix=np.where(v)[0]
            cost=np.abs(Ds[i][ix]-104)*1.5+dh[ix]*.5-np.minimum(room.ravel()[ix],50)*.5
            for q in used:cost=cost+np.maximum(0,95-np.hypot(ix%ww*G-X[q][0],ix//ww*G-X[q][1]))*3
            sup.append([int(v) for v in xy(ix[cost.argmin()])])
        near=(D[np.ix_(s,s)]+np.eye(m)*1e9).min(1);e=d0[s]
        sites[str(m)]=dict(seats=X[s].astype(int).tolist(),supplies=sup,center=np.round(e,1).tolist(),spread=round(float(np.ptp(e)/e.mean()),4),nearest=np.round(near,1).tolist())
    return pts,sites,rm[heart]
def store(n,row,rules):
    g,z,wall,rock,level,ramps,st=relief.build(n)
    pts,sites,_=place(n,row,g,z,wall)
    W,H=g.W,g.H;w,h=W,H
    f=nd.distance_transform_edt(~wall)-nd.distance_transform_edt(wall)
    v,u=np.mgrid[:h,:w].astype('f')/Q;raw=nd.map_coordinates(f.astype('f')*Q,[v,u],order=1,mode='nearest')
    solid=raw<=0
    edge=np.minimum(np.minimum(u*Q,W-u*Q),np.minimum(v*Q,H-v*Q));solid|=edge<18
    lim=(edge>34)
    lim&=np.hypot(u*Q-pts[7][0],v*Q-pts[7][1])>36
    cell=np.clip(np.rint(nd.uniform_filter(z,3)[2::4,2::4]*2),0,255).astype('u1');assert cell.shape==(H//8,W//8)
    d=[int(round(k*1024)) for yaw in row['angles'] for k in (math.cos(math.radians(yaw)),math.sin(math.radians(yaw)))]
    words=[w,h,n,row['mode'],row['hazard'],row['art'],row['cycle'],row['warn'],row['burst'],row['span'],row['radius'],*d,row['force'],row['key'],row['sides'],0]+sum(pts,[])
    for k in ('seats','supplies'):
        for r in sites.values():words+=sum(r[k],[])
    assert len(words)==115,len(words)
    blob=struct.pack('<4s127i',b'SHL1',*words,W,H,1,*([0]*9))+np.packbits(solid,axis=None,bitorder='little').tobytes()+np.packbits(lim,axis=None,bitorder='little').tobytes()+cell.tobytes()
    (rules/f'bay{n:02d}.bin').write_bytes(blob)
    rec=dict(sites=sites,points=pts,size=[W,H],area=int((~solid).sum()),raised=round(st['up'],3),ramps=[[round(float(q),2) for q in r] for r in ramps],lost=float(st['lost']))
    keep=rules.parent
    np.savez_compressed(keep/f'wide{n:02d}.npz',z=z.astype('f4'),wall=wall,rock=rock,level=level.astype('i1'))
    (keep/f'wide{n:02d}.json').write_text(json.dumps(rec))
    a=[v['spread'] for v in sites.values()];b=[min(v['nearest']) for v in sites.values()];q=[max(v['nearest'])/min(v['nearest']) for v in sites.values()]
    return f"{n:02d} open {st['open']:.2f} raised {st['up']:.2f} lost {int(st['lost'])} ramps {st['ramps']}-{st['gone']} heart {pts[0]} spread {max(a)*100:.1f}% nearest {min(b):.0f} ratio {max(q):.2f}"
if __name__=='__main__':
    from pathlib import Path
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp,roster
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);ids=[int(a) for a in sys.argv[2:]] or list(range(1,51))
    def job(n):
        try:return store(n,roster.ROWS[n],out)
        except Exception as e:
            import traceback;traceback.print_exc();return f'{n:02d} FAILED {e!r}'
    with ProcessPoolExecutor(6,mp_context=mp.get_context('fork')) as ex:
        for r in ex.map(job,ids):print(r,flush=True)
