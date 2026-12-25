# SPDX-License-Identifier: GPL-3.0-or-later
"""Raised ground for the wide charts. Flat tops, ramps that can be climbed,
and cliffs wherever the slope is too steep to walk. A cell is a wall because
of its height, never the other way round."""
import numpy as np, math
from scipy import ndimage as nd
import terra
from terra import Pad,L,any_of,all_of,Q
STEP=36.             # one storey, world units
VIEW=62.             # elevation of the fixed camera, degrees
BACK=math.tan(math.radians(VIEW))
STEEP=.60            # anything steeper is a cliff
def hexa(g,x,y,r):
    u,v=np.abs(g.x-x),np.abs(g.y-y);return r*.866-np.maximum(u,u*.5+v*.866)
def tri(x,p):return 4*np.abs(x/p-np.floor(x/p+.5))-1
# n -> (levels of the solid land between the channels, raised fields)
def tops(n,g):
    e,d,b=g.ell,g.disc,g.box;R=lambda f,l=1,clear=30:(f,l,clear)
    r=np.hypot(g.x-g.cx,g.y-g.cy)
    if n==1:return 0,[R(e(560,320,310,120,-8)),R(e(1200,560,350,135,-8)),R(e(1850,770,310,120,-8)),R(e(1200,560,170,62,-8),2)]
    if n in(2,3,6,10,17,20,23,27,30,34,35,36,45):return 2 if n in(3,20,23,30,36,10) else 1,[]
    if n==4:return 1,[R(d(820,800,330)),R(d(820,800,165),2)]
    if n==5:
        c=[(577,333),(428,596),(726,596),(1769,859),(1620,596),(1918,596),(1173,333),(1024,859)]
        return 0,[R(any_of(*[hexa(g,x,y,176) for x,y in c]),1,26),R(any_of(hexa(g,726,596,150),hexa(g,1620,596,150)),2,10)]
    if n==7:return 0,[R(d(900,720,225)),R(e(400,480,190,160)),R(e(1400,960,190,160)),R(e(1330,330,170,130)),R(e(470,1110,170,130))]
    if n==8:return 0,[R(b(560,600,170,330,8,60)),R(b(1610,600,170,330,-8,60)),R(b(1085,600,110,150,0,40),1)]
    if n==9:
        p=[(260,270,185,2),(700,210,150,1),(1160,250,200,1),(1580,330,165,0),(200,720,150,2),(610,640,205,1),(1090,730,230,0),(1590,800,180,1),(300,1160,190,1),(780,1130,185,0),(1270,1190,165,1),(1600,1200,130,0)]
        k=np.stack([np.hypot(g.x-x,g.y-y)-q for x,y,q,_ in p]);v=np.array([q[3] for q in p])[k.argmin(0)]
        lo=lambda m:np.where(m,1.,-1.)*(nd.distance_transform_edt(m)+nd.distance_transform_edt(~m))*Q
        return 1,[R(lo(v>=1),1,0),R(lo(v>=2),2,0)]
    if n==11:return 0,[R(g.ring(820,800,470,100),1,140),R(d(820,800,150),1)]
    if n==12:return 0,[R(g.line([(330,980),(270,700),(420,400),(740,250)],118,True),1),R(g.line([(1060,240),(1330,320),(1490,540)],96,True),1),R(e(1500,820,118,92,20),1),R(g.line([(560,1190),(840,1130),(1090,1200)],98,True),1),R(e(385,520,84,120,30),2)]
    if n==13:return 0,[R(135-np.abs(g.y-540-75*tri(g.x-120+190,380)),1,26),R(e(1200,540,240,62),2)]
    if n==14:return 0,[R(520-r,1,46),R(215-r,2,46)]
    if n==15:
        ln=lambda j:250+j*216+58*np.sin(g.x/210+j*1.3)+30*np.sin(g.x/97+j)
        return 0,[R(ln(5)-g.y,1,34),R(ln(3)-g.y,2,34),R(ln(1)-g.y,3,34)]
    if n==16:return 1,[R(e(1200,540,200,120)),R(e(420,330,120,170)),R(e(1980,760,120,170))]
    if n==18:return 0,[R(b(560,620,190,340,9,30)),R(b(1600,580,190,340,9,30)),R(b(1080,600,120,140,9,20))]
    if n==19:return 1,[R(d(900,1130,190)),R(e(900,280,210,140))]
    if n==21:return 0,[R(e(1200,540,350,520)),R(d(440,540,150)),R(d(1960,540,150))]
    if n==22:return 0,[R(d(x,y,236)) for x,y in ((430,420),(1330,360),(400,1080),(1400,1080))]+[R(e(900,760,190,150)),R(d(430,420,105),2),R(d(1400,1080,105),2)]
    if n==24:return 0,[R(e(760,560,230,160,-15)),R(e(1460,700,230,160,-15)),R(e(1090,330,170,110))]
    if n==25:return 0,[R(300-g.y,1,20),R(g.y-960,1,10)]
    if n==26:return 0,[R(g.poly([(470,560),(1190,500),(960,1130)]),1,40),R(d(860,730,120),2)]
    if n==28:return 1,[R(420-g.y+40*np.cos((g.x-900)/170),1,10)]
    if n==29:return 1,[R(e(900,470,250,130))]
    if n==31:return 0,[R(e(430,600,230,170)),R(e(1730,600,230,170)),R(e(1080,240,200,120)),R(e(1080,960,200,120))]
    if n==32:return 0,[R(e(720,960,190,230)),R(e(320,1480,200,150)),R(e(1120,1480,200,150)),R(e(720,300,230,130))]
    if n==33:return 0,[R(d(820,800,500),1,78),R(d(820,800,290),2,40)]
    if n==37:return 0,[R(e(1080,600,460,270)),R(e(1080,600,210,125),2)]
    if n==38:return 0,[R(b(1330,540,840,96,0,90),1,30),R(e(300,540,130,150))]
    if n==39:
        p=np.array([(780,-40),(900,160),(840,380),(1080,520),(1010,760),(1240,930),(1190,1240)]);x=np.interp(g.y,p[:,1],p[:,0])
        return 0,[R((x-g.x)*.93,1,0),R(e(1790,640,230,200)),R(e(330,560,190,170),2)]
    if n==40:return 1,[R(e(1080,600,150,250))]
    if n==41:
        q=np.hypot(g.x-40,g.y-1280);return 0,[R(np.minimum(q-640,1630-q),1,36),R(np.minimum(q-1000,1360-q),2,20)]
    if n==42:
        o=[];h=g.noise(330,1,51);c=[(i*128.2+(64.1 if j%2 else 0),j*111.) for j in range(14) for i in range(15)]
        v=lambda t:any_of(*[hexa(g,x,y,75) for x,y in c if h[min(h.shape[0]-1,int(y/Q)),min(h.shape[1]-1,int(x/Q))]>t]+[g.none()])
        return 0,[R(v(.25),1,20),R(v(1.05),2,10)]
    if n==43:return 0,[R(b(820,800,585,570),1,20),R(b(820,800,325,317),2,20)]
    if n==44:
        a=np.clip((g.x-330)/1740,0,1);return 0,[R(225*np.maximum(0,np.sin(np.pi*a**1.25))**.55-np.abs(g.y-540),1,40)]
    if n==46:return 0,[R(d(560,520,300),1,60),R(d(1250,560,300),1,60),R(d(900,1010,280),1,60),R(d(560,520,130),2)]
    if n==47:
        u,v=g.rot(1080,600,-38);return 0,[R(np.abs(v)-190,1,30)]
    if n==48:return 1,[R(b(1110,530,300,170,0,8),1,8),R(b(290,900,170,140,0,8)),R(b(1900,200,170,130,0,8))]
    if n==49:return 0,[R(400-r,1,20),R(190-r,2,20)]
    if n==50:return 0,[R(any_of(b(620,770,250,130,0,20),b(1780,310,250,130,0,20))),R(b(1200,540,210,150,0,20)),R(b(1200,540,110,80,0,10),2)]
    raise KeyError(n)

def solved(n):
    # The outline only changes with terra.py. Keep it between runs.
    import hashlib,inspect;from pathlib import Path
    src=''.join(inspect.getsource(f) for f in (L[n][2],terra.solve,terra.Pad))
    here=Path(__file__).resolve().parents[3]/'build'/'terra';here.mkdir(parents=True,exist_ok=True)
    f=here/f"{n:02d}_{hashlib.sha1(src.encode()).hexdigest()[:10]}.npz"
    g=Pad(n,L[n][0])
    if f.exists():
        z=np.load(f);g.rng=np.random.default_rng(n*7919);return g,np.unpackbits(z['m'],count=g.W*g.H).reshape(g.H,g.W)>0
    _,sea,_=terra.solve(n);np.savez(f,m=np.packbits(sea));g.rng=np.random.default_rng(n*7919);return g,sea

def build(n):
    """height (units), wall mask, both on a 2-unit grid, and the ramps."""
    kind,rough,fn=L[n];g,sea1=solved(n)
    sea=nd.uniform_filter(sea1.astype('f'),2)[::Q,::Q]>.5
    H,W=sea.shape;ys,xs=np.mgrid[:H,:W].astype('f')*Q
    dist=lambda m:nd.distance_transform_edt(m)*Q
    edge=np.minimum(np.minimum(xs,g.W-xs),np.minimum(ys,g.H-ys))
    # High country ends in a coastline of its own, not in a picture frame.
    # Each chart bends it differently: some corners are cut deep, some bulge.
    pw=float(g.rng.choice([2.6,3.4,4.6,6.]));u0,v0=np.abs(xs-g.W/2)/(g.W/2),np.abs(ys-g.H/2)/(g.H/2)
    oval=(1-(u0**pw+v0**pw)**(1/pw))*min(g.W,g.H)*.5
    shore=np.minimum(edge-30,oval+min(g.W,g.H)*.035)+26*g.noise(210,3)-6
    level=np.zeros((H,W),int);rock=~sea;rock|=edge<26
    deep,rises=tops(n,g)
    bend=9*g.noise(120,2) if rough>=2 else 0
    if deep:
        inner=(dist(rock)>12)&(edge>34)&(shore>10)
        inner=dist(dist(inner)<44)>0;inner=nd.binary_dilation(inner,iterations=20)&(dist(rock)>12)&(edge>34)&(shore>10)
        lab,k=nd.label(inner)
        for i in range(1,k+1):
            m=lab==i
            if m.sum()*Q*Q<24000 or dist(m).max()<52:continue
            full=nd.binary_dilation(m,iterations=8)&rock&(edge>30)&(shore>0)
            level[full]=1;rock[full]=False
            if deep>1:
                q=dist(m)>(120 if dist(m).max()>205 else 999)
                level[q]=2
    for f,l,clear in rises:
        f=f+bend;m=(f>0)&(edge>28)
        # A summit that breaks through a wall takes the wall's place.
        if clear:rock&=~((np.abs(f)<clear)&(edge>34))
        level[m]=np.maximum(level[m],l)
    rock|=edge<24
    lv0=level.copy()
    base=level*STEP
    ramps=[]
    ground=base.astype('f').copy()
    open_=~rock
    for top in range(1,level.max()+1):
        lab,k=nd.label(level>=top)
        for i in range(1,k+1):
            m=lab==i;area=m.sum()*Q*Q
            if area<9000:level[m]=top-1;ground[m]=(top-1)*STEP;continue
            sd=nd.gaussian_filter(dist(m)-dist(~m),5)
            gy,gx=np.gradient(sd);mag=np.hypot(gx,gy)+1e-6
            by,bx=np.where((np.abs(sd)<2.5)&(edge>95))
            if not len(by):continue
            pick=g.rng.permutation(len(by))[:900];cand=[]
            for q in pick:
                y,x=by[q],bx[q];nx,ny=-gx[y,x]/mag[y,x],-gy[y,x]/mag[y,x]
                best=None
                for hw in (66,52,40,32):
                    for run,shift in ((118,0.),(118,.5),(96,0.),(96,.5),(118,1.),(84,.5),(84,1.)):
                        # t runs from the foot (0) up to the top (1).
                        t=np.arange(-46,run+48,6);v=np.arange(-hw-4,hw+5,8)
                        T,V=np.meshgrid(t,v,indexing='ij');off=shift*run-T
                        X=x*Q+nx*off-ny*V;Y=y*Q+ny*off+nx*V
                        ix=(X/Q).astype(int);iy=(Y/Q).astype(int)
                        if ix.min()<16 or iy.min()<16 or ix.max()>=W-16 or iy.max()>=H-16:continue
                        lo=(T<run*(1-0)*0-2)|(off>4);hi=off<-6
                        ok=open_[iy,ix]
                        a=(level[iy,ix]==top)|~hi;b=(level[iy,ix]==top-1)|~(off>8)
                        # Loose rocks on the way are cleared; solid ends are not.
                        bad=(~a).mean()+(~b).mean()+(~ok).mean()*.7
                        if bad<.035:best=(hw,run,shift,bad);break
                    if best:break
                if best:cand.append((x*Q,y*Q,nx,ny)+best)
            if not cand:continue
            per=len(by)*Q/2.5;want=int(np.clip(round(per/620),2,5));chosen=[]
            cand=np.array(cand);score=cand[:,4]*2.2-cand[:,7]*600
            first=int(score.argmax());chosen=[first]
            while len(chosen)<want:
                d=np.min([np.hypot(cand[:,0]-cand[c,0],cand[:,1]-cand[c,1]) for c in chosen],0)
                s=np.minimum(d,520)+score*1.3;s[d<230]=-1e9
                c=int(s.argmax())
                if s[c]<-1e8:break
                chosen.append(c)
            for c in chosen:
                x,y,nx,ny,hw,run,shift,_=cand[c]
                off=(xs-x)*nx+(ys-y)*ny;v=-(xs-x)*ny+(ys-y)*nx;t=shift*run-off
                s=(np.abs(v)<hw)&(t>=0)&(t<=run);
                ground[s]=(top-1+np.clip(t[s]/run,0,1))*STEP
                near=(np.abs(v)<hw+4)&(t>-46)&(t<run+46);rock&=~(near&(edge>40))
                ramps.append((x+nx*shift*run,y+ny*shift*run,-nx,-ny,hw,run,top))
    def settle():
        z=nd.gaussian_filter(ground,1.3)
        gy,gx=np.gradient(z,Q);cliff=np.hypot(gx,gy)>STEEP
        # A top may never hide the ground behind it from the fixed camera.
        lim=z.copy()
        for r in range(1,H):lim[r]=np.minimum(lim[r],lim[r-1]+BACK*Q*.98)
        up=z-lim>1.2
        free=~(rock|cliff|up);ink=dist(free);lab,k=nd.label(ink>=21)
        return z,lim,up,free,ink,lab,np.bincount(lab.ravel(),minlength=k+1)
    def way(k,free):
        # Widest path from the foot to the top that stays beside the ramp.
        x,y,ux,uy,hw,run,_=k;t=np.arange(-44,run+56,3);v=np.arange(-hw-8,hw+9,3)
        X=np.rint((x+ux*t[None]-uy*v[:,None])/Q).astype(int);Y=np.rint((y+uy*t[None]+ux*v[:,None])/Q).astype(int)
        ins=(X>=0)&(X<W)&(Y>=0)&(Y<H);box=np.s_[max(0,Y.min()-30):Y.max()+31,max(0,X.min()-30):X.max()+31]
        near=nd.distance_transform_edt(free[box])*Q;oy,ox=box[0].start,box[1].start
        room=np.where(ins,near[(Y-oy).clip(0,near.shape[0]-1),(X-ox).clip(0,near.shape[1]-1)],0);wide=0
        for q in (6,10,14,18,24,30):
            lab,_=nd.label(room>=q);a=set(np.unique(lab[:,(t>-40)&(t<4)]))-{0};b=set(np.unique(lab[:,(t>run-4)&(t<run+50)]))-{0}
            if a&b:wide=2*q
        return wide
    def along(k):
        x,y,ux,uy,hw,run,_=k;return (xs-x)*ux+(ys-y)*uy,np.abs(-(xs-x)*uy+(ys-y)*ux)
    def mend():
        # A ramp that ends at a lip or against a rock gets level ground at
        # both ends. One that still leads nowhere is taken away again.
        for turn in range(3):
            free=settle()[3];poor=[k for k in ramps if k[5]>=60 and way(k,free)<36]
            if not poor:break
            for k in poor:
                t,v=along(k);hw,run,top=k[4:]
                if turn<2:
                    reach=(34,58)[turn];keep=edge>36
                    a=(v<hw)&(t>-reach)&(t<0)&keep&(np.abs(ground-(top-1)*STEP)<STEP*1.2);b=(v<hw)&(t>run)&(t<run+reach)&keep&(np.abs(ground-top*STEP)<STEP*1.2)
                    for j in ramps:
                        if j is not k:
                            q,w=along(j);other=(w<j[4]+2)&(q>-2)&(q<j[5]+2);a&=~other;b&=~other
                    ground[a]=(top-1)*STEP;ground[b]=top*STEP;m=(v<hw)&(t>=0)&(t<=run);ground[m]=(top-1+np.clip(t[m]/run,0,1))*STEP
                    rock[(v<hw+4)&(t>-reach-10)&(t<run+reach+10)&(edge>40)]=False
                else:
                    m=(v<=hw+2)&(t>=-2)&(t<=run+2)
                    for j in ramps:
                        if j is not k:
                            q,w=along(j);m&=~((w<j[4]+2)&(q>-2)&(q<j[5]+2))
                    ground[m]=(level*STEP)[m];ramps.remove(k);gone.append(k)
    def ledges():
        nonlocal rock
        # Both ends of a ramp have to open onto real ground. A shelf behind a
        # rock is joined to its terrace; one with nothing near is closed.
        moved=0
        for k in list(ramps):
            if k[5]<60:continue
            z,_,_,free,_,_,_=settle();on=np.zeros_like(free)
            for j in ramps:q,w=along(j);on|=(w<j[4]+3)&(q>6)&(q<j[5]-6)
            lab,m=nd.label(dist(free&~on)>=19);area=np.bincount(lab.ravel(),minlength=m+1)*Q*Q;area[0]=0
            t,v=along(k);x,y,ux,uy,hw,run,_=k
            for at,zone in ((run+22,(v<hw)&(t>run-6)&(t<run+50)),(-22,(v<hw)&(t>-44)&(t<6))):
                ids=np.unique(lab[zone]);have=area[ids].max(initial=0)
                if have>=3600:continue
                cx,cy=x+ux*at,y+uy*at;i,j=int(np.clip(cy/Q,0,H-1)),int(np.clip(cx/Q,0,W-1));h=float(np.median(z[zone&free])) if (zone&free).any() else float(z[i,j])
                goal=(area[lab]>=6000)&(np.abs(z-h)<6);goal&=~np.isin(lab,ids)
                if goal.any():
                    Y,X=np.where(goal);o=np.hypot(X*Q-cx,Y*Q-cy);b=int(o.argmin());L=float(o[b]);d=np.array([X[b]*Q-cx,Y[b]*Q-cy])/max(L,1)
                    a=(xs-cx)*d[0]+(ys-cy)*d[1];c=np.abs(-(xs-cx)*d[1]+(ys-cy)*d[0]);lane=(c<34)&(a>-20)&(a<L+26)&(edge>36)&~on
                    low=(lane&free&(np.abs(ground-h)>8)).sum()/max(1,lane.sum())
                    if L<330 and low<.30:ground[lane]=h;rock[lane]=False;moved+=1;continue
                if at>0 and have<900 or at<0:
                    if k in ramps:
                        m0=(v<=hw+2)&(t>=-2)&(t<=run+2)
                        for j in ramps:
                            if j is not k:q,w=along(j);m0&=~((w<j[4]+2)&(q>-2)&(q<j[5]+2))
                        ground[m0]=(level*STEP)[m0];ramps.remove(k);gone.append(k);moved+=1
                    if have<1800:
                        shut=dist(~np.isin(lab,ids[ids>0]))<12
                        for j in ramps:q,w=along(j);shut&=~((w<j[4]+6)&(q>-50)&(q<j[5]+50))
                        rock=rock|shut
                    break
        return moved
    gone=[];mend();ledges()
    # Everything large must be reachable. Whatever a summit cut off gets its
    # own way up or down at the narrowest place, no steeper than a ramp.
    tried=[];tried_ok=[]
    def join():
        nonlocal rock
        for _ in range(26):
            z,lim,up,free,ink,lab,c=settle();c[0]=0;main=int(c.argmax())
            order=[i for i in np.argsort(-c) if i!=main and c[i]*Q*Q>3600]
            if not order:break
            i=order[0];m=lab==i
            d,ix=nd.distance_transform_edt(lab!=main,return_indices=True)
            yy,xx=np.where(m);o=np.argsort(d[yy,xx]);o=o[np.unique(np.geomspace(1,len(o),260).astype(int)-1)]
            best=None
            for q in o:
                y,x=yy[q],xx[q];Y,X=ix[0][y,x],ix[1][y,x]
                if any(np.hypot((x+X)*Q/2-t[0],(y+Y)*Q/2-t[1])<70 for t in tried):continue
                a0,b0=np.array([X,Y],float)*Q,np.array([x,y],float)*Q
                dh=abs(z[Y,X]-z[y,x]);gap=np.hypot(*(b0-a0));u=(b0-a0)/max(gap,1)
                run=max(gap,dh/.40);c0=(a0+b0)/2;p0,p1=c0-u*run/2,c0+u*run/2
                if min(p0.min(),p1.min())<44 or max(p0[0],p1[0])>g.W-44 or max(p0[1],p1[1])>g.H-44:pen=400
                else:pen=0
                cost=run+pen
                if best is None or cost<best[0]:best=(cost,p0,p1,z[Y,X],z[y,x],run)
            if best is None:rock|=(dist(~m)<30);continue
            _,p0,p1,h0,h1,run=best;tried.append((p0+p1)/2);u=(p1-p0)/run
            t=(xs-p0[0])*u[0]+(ys-p0[1])*u[1];v=-(xs-p0[0])*u[1]+(ys-p0[1])*u[0];hw=36
            strip=(np.abs(v)<hw)&(t>-4)&(t<run+4)&(edge>30)
            ground[strip]=(h0+(h1-h0)*np.clip(t[strip]/run,0,1))
            rock&=~((np.abs(v)<hw)&(t>-34)&(t<run+34)&(edge>30));tried_ok.append(1)
            if abs(h1-h0)>8:ramps.append((p0[0],p0[1],u[0],u[1],hw,run,max(h0,h1)/STEP) if h1>h0 else (p1[0],p1[1],-u[0],-u[1],hw,run,max(h0,h1)/STEP))
    join()
    if ledges():join();mend();join()
    opened=len(tried_ok);free=settle()[3]
    weak=[k for k in ramps if k[5]>=60 and way(k,free)<28]
    z,lim,up,free,ink,lab,c=settle();c[0]=0
    ok=free&(dist(lab!=c.argmax())<23)
    lab,k=nd.label(free&~ok&(ink>8));cnt=np.bincount(lab.ravel());big=[i for i in range(1,k+1) if cnt[i]*Q*Q>6000]
    if weak:print(n,'weak',[(int(k[0]),int(k[1]),int(way(k,free))) for k in weak],flush=True)
    stats=dict(W=g.W,H=g.H,open=float(ok.mean()),up=float((ok&(level>0)).sum()/max(1,ok.sum())),two=float((ok&(level>1)).mean()),ramps=len(ramps),gone=len(gone),weak=len(weak),cut=opened,lost=sum(cnt[i] for i in big)*Q*Q)
    return g,np.where(up,lim,z),~ok,rock,level,ramps,stats
if __name__=='__main__':
    import sys
    from pathlib import Path
    from PIL import Image
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    ids=[int(a) for a in sys.argv[2:]] or sorted(L)
    def one(n):
        try:g,z,wall,rock,lev,ramps,st=build(n)
        except Exception as e:
            import traceback;traceback.print_exc();return n,repr(e)
        gy,gx=np.gradient(nd.gaussian_filter(z,1.),Q);sh=np.clip(.86+gx*.35+gy*.35,.35,1.25)
        pal=np.array([(92,128,140),(150,160,110),(206,170,96),(240,214,170)],'f')
        lv=np.clip(z/STEP,0,2.999);i=lv.astype(int);f=(lv-i)[...,None];c=pal[i]*(1-f)+pal[i+1]*f
        c=c*sh[...,None];c[wall]=c[wall]*.28;c[rock]=(20,22,30)
        Image.fromarray(np.clip(c,0,255).astype('u1')).save(out/f'{n:02d}.png')
        return n,{k:(round(float(v),3) if isinstance(v,float) else int(v)) for k,v in st.items()}
    with ProcessPoolExecutor(6,mp_context=mp.get_context('fork')) as ex:
        for r in ex.map(one,ids):print(*r,flush=True)
