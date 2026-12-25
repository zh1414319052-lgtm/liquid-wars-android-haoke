# SPDX-License-Identifier: GPL-3.0-or-later
"""Fifty wide charts, each with its own skeleton. Three times the area of a
first chart in several proportions. A layout returns a field: > 0 is open."""
import numpy as np, math
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
SIZE=dict(A=(2160,1200),B=(2400,1080),C=(1800,1440),D=(1440,1800),S=(1640,1600))
Q=2 # drafting resolution, world units per sample
TAU=math.tau
class Pad:
    def __init__(s,n,kind):
        s.n=n;s.W,s.H=SIZE[kind];s.kind=kind
        s.cx,s.cy=s.W/2,s.H/2
        s.rng=np.random.default_rng(97310+n*577)
        y,x=np.mgrid[0:s.H:Q,0:s.W:Q].astype('f')
        s.x0,s.y0=x,y;s.x,s.y=x,y
    # --- fields
    def noise(s,scale,oct=1,seed=None):
        r=np.random.default_rng(seed) if seed is not None else s.rng
        out=np.zeros_like(s.x0);amp=1.;tot=0
        for _ in range(oct):
            h,w=int(s.H/scale)+4,int(s.W/scale)+4
            g=r.standard_normal((h,w)).astype('f')
            jj=(s.y0/scale+1);ii=(s.x0/scale+1)
            out+=amp*nd.map_coordinates(g,[jj,ii],order=3,mode='nearest');tot+=amp*amp
            amp*=.5;scale*=.5
        return out/math.sqrt(tot)
    def warp(s,amp,scale):
        s.x=s.x0+amp*s.noise(scale);s.y=s.y0+amp*s.noise(scale);return s
    def flat(s):s.x,s.y=s.x0,s.y0;return s
    def none(s,v=-90.):return np.full_like(s.x0,v)
    # --- shapes, positive inside
    def disc(s,x,y,r):return r-np.hypot(s.x-x,s.y-y)
    def rot(s,x,y,a):
        c,n=math.cos(math.radians(a)),math.sin(math.radians(a))
        dx,dy=s.x-x,s.y-y
        return dx*c+dy*n,-dx*n+dy*c
    def ell(s,x,y,a,b,ang=0):
        u,v=s.rot(x,y,ang);k=np.hypot(u/a,v/b)
        return (1-k)*min(a,b)*np.where(k>1,1.,1.)
    def box(s,x,y,hw,hh,ang=0,r=0):
        u,v=s.rot(x,y,ang);u=np.abs(u)-hw+r;v=np.abs(v)-hh+r
        return r-(np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0))
    def cut(s,x,y,hw,hh,c):
        u=np.abs(s.x-x)-hw;v=np.abs(s.y-y)-hh
        return np.minimum(np.minimum(-u,-v),(-u-v-c)*.7071)
    def line(s,pts,r,curve=False,close=False):
        p=np.array(pts,float);w=np.broadcast_to(np.array(r,float),(len(p),)).copy()
        if close:p=np.vstack([p,p[:1]]);w=np.append(w,w[0])
        if curve and len(p)>2:
            t=np.arange(len(p));u=np.linspace(0,len(p)-1,(len(p)-1)*7+1)
            p=CubicSpline(t,p,bc_type='periodic' if close else 'natural')(u);w=np.interp(u,t,w)
        out=s.none(-1e4)
        for a,b,ra,rb in zip(p[:-1],p[1:],w[:-1],w[1:]):
            d=b-a;L=max(1e-6,float(d@d))
            t=np.clip(((s.x-a[0])*d[0]+(s.y-a[1])*d[1])/L,0,1)
            np.maximum(out,ra+(rb-ra)*t-np.hypot(s.x-a[0]-d[0]*t,s.y-a[1]-d[1]*t),out=out)
        return out
    def ring(s,x,y,R,w,gaps=(),gw=60,sq=1.,ang=0):
        u,v=s.rot(x,y,ang);v=v/sq;d=np.hypot(u,v);f=w-np.abs(d-R)
        th=np.arctan2(v,u)
        for g in gaps:
            k=np.abs((th-math.radians(g)+math.pi)%TAU-math.pi)*R
            f=np.minimum(f,k-gw)
        return f
    def poly(s,pts):
        p=np.array(pts,float);inside=np.zeros(s.x.shape,bool);dist=np.full_like(s.x,1e9)
        for a,b in zip(p,np.roll(p,-1,0)):
            d=b-a;t=np.clip(((s.x-a[0])*d[0]+(s.y-a[1])*d[1])/max(1e-6,d@d),0,1)
            dist=np.minimum(dist,np.hypot(s.x-a[0]-d[0]*t,s.y-a[1]-d[1]*t))
            c=((a[1]<=s.y)&(s.y<b[1]))|((b[1]<=s.y)&(s.y<a[1]))
            with np.errstate(divide='ignore',invalid='ignore'):
                inside^=c&(s.x<(b[0]-a[0])*(s.y-a[1])/(b[1]-a[1])+a[0])
        return np.where(inside,dist,-dist)
    def cells(s,sites,k=2,metric=2):
        t=cKDTree(np.array(sites,float))
        d,i=t.query(np.c_[s.x.ravel(),s.y.ravel()],k=k,p=metric)
        return d.reshape(*s.x.shape,k),i.reshape(*s.x.shape,k)
    def scatter(s,gap,tries=6000,inside=None,edge=40):
        out=[]
        for _ in range(tries):
            p=s.rng.uniform([edge,edge],[s.W-edge,s.H-edge])
            if inside is not None and inside[int(p[1]/Q),int(p[0]/Q)]<=0:continue
            if all(np.hypot(*(p-q))>=gap for q in out):out.append(p)
        return out
    def frame(s,m=46,r=130,amp=14,scale=150):
        return s.box(s.cx,s.cy,s.cx-m,s.cy-m,0,r)+amp*s.noise(scale,2)
    def oval(s,m=40,amp=14,scale=170):
        return s.ell(s.cx,s.cy,s.cx-m,s.cy-m)+amp*s.noise(scale,2)
U=np.maximum;N=np.minimum
def all_of(*f):
    o=f[0]
    for k in f[1:]:o=N(o,k)
    return o
def any_of(*f):
    o=f[0]
    for k in f[1:]:o=U(o,k)
    return o
L={}
def chart(n,kind,rough=3.):
    def deco(fn):L[n]=(kind,rough,fn);return fn
    return deco
def pol(cx,cy,r,a,sq=1.):return (cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))*sq)

@chart(1,'B',4)
def yardangs(g):
    f=g.box(g.cx,g.cy,1150,470,-4,260)+26*g.noise(260,2)
    k=0
    for j,y in enumerate((210,400,560,730,890)):
        for i in range(5):
            x=150+i*500+(250 if j%2 else 0)+g.rng.uniform(-50,50)
            if x>2330:continue
            f=N(f,-g.ell(x,y+g.rng.uniform(-22,22),g.rng.uniform(150,225),g.rng.uniform(33,56),g.rng.uniform(-13,-3)))
    return f
@chart(2,'A',5)
def fjord(g):
    g.warp(20,170)
    f=g.line([(60,640),(480,560),(900,640),(1330,560),(1720,640),(2110,560)],[100,92,120,95,98,100],True)
    for x,y,dx,dy in ((300,590,-60,-440),(640,570,70,-450),(1040,620,-40,-480),(1480,570,60,-430),(1830,620,40,-460),(420,590,60,450),(820,620,-70,470),(1240,590,60,450),(1620,620,-30,440),(1950,600,50,430)):
        f=U(f,g.line([(x,y),(x+dx*.2,y+dy*.45),(x+dx,y+dy)],[70,58,74],True))
    f=any_of(f,g.line([(240,150),(700,120)],44),g.line([(1000,140),(1540,140)],46),g.line([(1540,150),(1870,160)],44),g.line([(480,1040),(760,1090)],44),g.line([(1300,1050),(1600,1060),(2000,1030)],44,True))
    return f
@chart(3,'A',6)
def lavaplates(g):
    s=[(230,220),(620,170),(1010,230),(1500,170),(1930,250),(190,640),(560,560),(960,620),(1350,520),(1720,620),(2050,680),(330,1010),(760,990),(1180,1010),(1590,1040),(1980,1030)]
    g.warp(16,120);d,i=g.cells(s);e=(d[...,1]-d[...,0])*.5
    f=50-e
    for k in (6,9,13):f=np.where(i[...,0]==k,U(f,e*1.-34),f)
    f=any_of(f,g.disc(1080,600,150))
    return N(f,g.frame(40,90))
@chart(4,'S',5)
def buttress(g):
    g.warp(14,140);f=g.disc(820,800,770)+22*g.noise(240,2)
    for k in range(8):
        a=k*45+10;r0=250 if k%2 else 330
        p=[pol(820,800,r,a+(r-r0)*.07) for r in (r0,430,570,(700 if k%2 else 900))]
        f=N(f,-g.line(p,[26,42,56,72],True))
    f=N(f,-g.ell(820,800,86,72,25))
    for k in range(8):f=N(f,-g.disc(*pol(820,800,520+60*(k%2),k*45+36),34))
    return f
@chart(5,'A',1.5)
def honeycomb(g):
    r=172;f=g.none();doors=[]
    cen=[]
    for j in range(5):
        for i in range(8):
            x=130+i*r*1.732+(r*.866 if j%2 else 0);y=70+j*r*1.53
            if 40<x<2130 and 30<y<1180:cen.append((x,y))
    for x,y in cen:
        u,v=np.abs(g.x-x),np.abs(g.y-y)
        h=(r*.866-13)-np.maximum(u,u*.5+v*.866);f=U(f,h)
    g.rng.shuffle(cen)
    for a in range(len(cen)):
        for b in range(a):
            if math.dist(cen[a],cen[b])<r*1.9 and g.rng.random()<.66:
                f=U(f,g.line([cen[a],cen[b]],g.rng.uniform(38,58)))
    for x,y in cen[:9]:f=N(f,-g.disc(x,y,48))
    return N(f,g.cut(g.cx,g.cy,1050,570,120))
@chart(6,'B',5)
def braid(g):
    f=g.none();g.warp(14,130)
    for a,p,b,w in ((230,0,300,62),(250,2.1,540,70),(230,4.1,780,62),(330,1.,540,50)):
        xs=np.linspace(30,2370,17);f=U(f,g.line([(x,b+a*.72*math.sin(x/265+p)) for x in xs],[w+16*math.sin(k*1.7+p) for k in range(17)],True))
    f=any_of(f,g.disc(1200,540,120),g.disc(330,540,96),g.disc(2070,540,96))
    return N(f,g.frame(36,160))
@chart(7,'C',4)
def karst(g):
    f=g.oval(36,30,240)
    for j in range(7):
        for i in range(9):
            x=70+i*212+(106 if j%2 else 0)+g.rng.uniform(-44,44);y=80+j*212+g.rng.uniform(-44,44)
            if math.hypot(x-900,y-720)<120:continue
            f=N(f,-g.ell(x,y,g.rng.uniform(34,78),g.rng.uniform(32,62),g.rng.uniform(0,180)))
    return f
@chart(8,'A',3)
def logs(g):
    f=g.frame(44,210,30,250)
    for x,y,l,a in ((330,300,235,28),(300,820,240,-52),(690,620,215,78),(760,200,200,-14),(700,1010,240,9),(1060,380,190,60),(1130,860,235,-31),(1430,190,215,12),(1480,600,240,-70),(1530,1010,215,22),(1850,360,225,-40),(1880,820,240,48),(1240,600,110,5)):
        f=N(f,-g.box(x,y,l,27,a,22))
    return f
@chart(9,'C',5)
def pools(g):
    p=[(260,270,185),(700,210,150),(1160,250,200),(1580,330,165),(200,720,150),(610,640,205),(1090,730,230),(1590,800,180),(300,1160,190),(780,1130,185),(1270,1190,165),(1600,1200,130)]
    f=any_of(*[g.disc(*q) for q in p])+0
    for a,b in ((0,1),(1,2),(2,3),(0,4),(1,5),(4,5),(5,6),(2,6),(3,7),(6,7),(4,8),(8,9),(5,9),(9,10),(6,10),(10,11),(7,11),(0,5)):
        f=U(f,g.line([p[a][:2],p[b][:2]],40))
    for x,y,r in ((1090,730,70),(260,270,48),(1160,250,52),(610,640,50),(300,1160,46),(780,1130,44)):f=N(f,-g.disc(x+18,y-14,r))
    return f
@chart(10,'A',6)
def cave(g):
    f=(g.noise(185,2,411)*88+30)
    f=any_of(f,g.disc(1080,600,150),g.ell(300,300,190,140),g.ell(1850,880,200,150),g.ell(330,920,190,130),g.ell(1830,270,190,130))
    return N(f,g.oval(26,30,240)+90)
@chart(11,'S',5)
def crater(g):
    f=g.disc(820,800,790)+20*g.noise(260,2)
    f=N(f,-g.ring(820,800,470,46,(20,105,200,290),74))
    f=N(f,-g.ell(820,800,96,80,20))
    for x,y,r,gp in ((330,330,120,(60,200)),(1330,400,130,(130,250)),(1240,1290,140,(210,330)),(360,1240,120,(310,100))):
        f=N(f,-g.ring(x,y,r,24,gp,40))
    for a in range(0,360,45):f=N(f,-g.disc(*pol(820,800,300,a+18),26))
    return f
@chart(12,'C',5)
def atoll(g):
    # A broken chain of low islands around one side of a lagoon. The open sea
    # takes the far corner, coral heads stand in the shallows.
    g.warp(12,120);f=g.frame(40,240,24,240)
    for x,y,a,b,q in ((1700,1330,360,250,-35),(110,1330,190,130,30),(1690,60,150,90,25)):f=N(f,-g.ell(x,y,a,b,q))
    for x,y,a,b,q in ((800,610,84,46,20),(1010,770,128,50,-38),(690,860,58,70,10),(1190,560,52,40,0),(980,480,60,34,-10),(1260,940,70,38,25)):f=N(f,-g.ell(x,y,a,b,q))
    return f
@chart(13,'B',2)
def zigzag(g):
    f=g.cut(g.cx,g.cy,1160,500,150)
    for j,y in enumerate((300,540,780)):
        pts=[(120+i*190,y+(75 if (i+j)%2 else -75)) for i in range(13)]
        ln=g.line(pts,25)
        for k in range(3):
            gx=300+j*150+k*760;ln=N(ln,np.abs(g.x-gx)-62)
        f=N(f,-ln)
    return f
@chart(14,'S',3)
def rings(g):
    g.warp(12,260);f=g.disc(820,800,775)+14*g.noise(200,2)
    for R,gp in ((210,(40,220)),(365,(130,310,10)),(520,(60,180,290)),(665,(20,110,230,330))):
        f=N(f,-g.ring(820,800,R,25,gp,60))
    return N(f,-g.disc(820,800,62))
@chart(15,'D',2.5)
def terraces(g):
    f=g.frame(44,120,18,200)
    for j in range(7):
        y0=250+j*216;w=g.line([(x,y0+58*math.sin(x/210+j*1.3)+30*math.sin(x/97+j)) for x in range(-40,1500,70)],21,True)
        for gx in ((260,980),(620,1260),(180,820),(500,1180),(300,900),(700,1290),(220,1010))[j]:w=N(w,np.abs(g.x-gx)-66)
        f=N(f,-w)
    for x,y in ((720,360),(330,560),(1080,790),(420,1010),(1010,1230),(520,1450),(1150,1620)):f=N(f,-g.ell(x,y,74,30,g.rng.uniform(-20,20)))
    return f
@chart(16,'B',5)
def headlands(g):
    f=g.frame(36,120,18,220)
    for i in range(7):
        x=240+i*320;top=i%2==0;d=g.rng.uniform(590,680);b=0 if top else 1080
        s=1 if top else -1
        f=N(f,-g.poly([(x-105,b-s*50),(x+105,b-s*50),(x+62,b+s*d*.62),(x+14,b+s*d),(x-42,b+s*d*.9),(x-70,b+s*d*.45)]))
    for i in range(6):f=N(f,-g.disc(400+i*320,540+(-1)**i*250,34))
    return f
@chart(17,'A',3)
def leaf(g):
    a=np.clip((g.x-70)/2020,0,1);half=520*np.maximum(0,np.sin(np.pi*a**.82))**.8
    out=(half-np.abs(g.y-600))*.8;f=N(out,60-np.abs(np.abs(g.y-600)-half+62)) # rim path
    f=U(f,g.line([(70,600),(700,585),(1400,612),(2100,600)],[60,74,70,46],True))
    for i in range(6):
        x=320+i*285
        for s in (-1,1):
            h=520*math.sin(math.pi*min(1,((x+190-70)/2020))**.82)**.8-40
            f=U(f,g.line([(x,600),(x+95,600+s*h*.5),(x+230,600+s*h)],[52,44,46],True))
    return N(any_of(f,g.disc(1080,600,120)),out-6)
@chart(18,'A',1.5)
def bamboo(g):
    f=g.frame(40,90,10,180)
    u,v=g.rot(1080,600,9)
    for i in range(-5,6):
        w=20+4*(i%3)-np.abs(u-i*182-26*np.sin(v/190+i))
        for q in range(3):
            c=-430+q*390+((i*137)%230);w=N(w,np.abs(v-c)-56)
        f=N(f,-w)
    return f
@chart(19,'C',5)
def moraine(g):
    f=g.frame(38,260,26,260)
    for x,y,r,a in ((420,400,250,200),(430,430,130,200),(1320,380,260,330),(1300,420,135,330),(900,760,270,90),(900,730,140,90),(380,1090,230,150),(1420,1080,240,20)):
        c=math.radians(a);f=N(f,-N(g.disc(x,y,r),-g.disc(x+math.cos(c)*r*.42,y+math.sin(c)*r*.42,r*.86)))
    return f
@chart(20,'A',3)
def mesas(g):
    s=[(170,180),(500,250),(860,150),(1290,230),(1660,150),(2010,290),(250,560),(640,640),(1080,600),(1500,560),(1920,650),(180,980),(560,1050),(960,1010),(1370,1060),(1740,980),(2060,1080)]
    d,i=g.cells(s,2,1);e=(d[...,1]-d[...,0])*.42
    f=47-e
    f=np.where(i[...,0]==8,U(f,e*.8-10),f);f=np.where(np.isin(i[...,0],(3,12)),U(f,e-34),f)
    return any_of(N(f,g.cut(1080,600,1040,560,150)),g.disc(1080,600,150))
@chart(21,'B',5)
def halls(g):
    f=any_of(g.ell(440,540,400,460),g.ell(1200,540,330,430),g.ell(1960,540,400,460))+18*g.noise(170,2)
    for y in (250,830):f=any_of(f,g.line([(700,y),(980,y)],52),g.line([(1420,y),(1700,y)],52))
    for cx in (440,1960):
        for a in range(0,360,60):f=N(f,-g.ell(*pol(cx,540,215,a+8),48,34,a))
    for a in range(0,360,72):f=N(f,-g.disc(*pol(1200,540,235,a+18),40))
    return f
@chart(22,'C',4)
def springs(g):
    f=g.frame(40,320,34,300)
    for cx,cy in ((430,420),(1330,360),(900,760),(400,1080),(1400,1080)):
        for k in range(3):
            x,y=pol(cx,cy,112,k*120+cx%90);f=N(f,-g.disc(x,y,g.rng.uniform(56,80)))
    for x,y in ((880,300),(880,1230),(180,740),(1620,730)):f=N(f,-g.disc(x,y,58))
    return f
@chart(23,'A',5)
def veins(g):
    n=[(150,1040),(420,800),(620,860),(900,600),(1180,640),(1420,400),(1660,450),(2010,170),(400,460),(200,250),(700,300),(1000,170),(1230,900),(1500,1040),(1850,960),(1960,650),(620,1090),(1330,130)]
    f=any_of(*[g.disc(x,y,r) for (x,y),r in zip(n,(110,84,60,130,90,95,64,120,90,115,84,96,90,110,120,90,80,74))])
    for a,b,w in ((0,1,60),(1,2,56),(2,3,60),(3,4,72),(4,5,60),(5,6,56),(6,7,60),(1,8,48),(8,9,54),(8,10,48),(10,11,48),(10,3,50),(4,12,54),(12,13,52),(13,14,52),(14,15,50),(15,6,50),(2,16,46),(16,13,44),(11,17,44),(17,5,46),(9,10,44)):
        p,q=np.array(n[a],float),np.array(n[b],float);m=(p+q)/2+np.array([-(q-p)[1],(q-p)[0]])*g.rng.uniform(-.22,.22)
        f=U(f,g.line([p,m,q],w))
    return f
@chart(24,'A',5)
def moor(g):
    f=any_of(g.ell(620,640,580,500,-8),g.ell(1540,640,580,500,8),g.ell(1080,800,420,360))+30*g.noise(230,2)
    for x,y,a,b,r in ((470,480,150,80,30),(560,860,170,76,-15),(980,640,86,150,10),(1300,900,150,74,20),(1560,460,160,84,-28),(1720,800,120,90,40),(1240,620,60,44,0),(260,700,64,86,0),(1900,560,58,90,0)):
        f=N(f,-(g.ell(x,y,a,b,r)+14*g.noise(120)))
    return f
@chart(25,'B',5)
def arches(g):
    f=g.line([(60,820),(700,880),(1300,810),(1800,880),(2340,820)],[150,165,140,165,150],True)
    for i in range(6):
        x=230+i*388;f=U(f,g.ell(x,560,118,230)) ;f=U(f,g.disc(x,380,128))
    f=U(f,g.line([(200,180),(800,150),(1500,190),(2200,160)],[62,56,60,62],True))
    for x in (230,1006,1782,2170):f=U(f,g.line([(x,180),(x,400)],46))
    for i in range(7):f=N(f,-g.disc(190+i*340,840+(-1)**i*38,40+8*(i%2)))
    return f
@chart(26,'S',1.5)
def beams(g):
    f=g.cut(820,800,775,755,240)
    for x,y,l,a,w in ((820,500,650,24,30),(820,1090,650,-22,30),(500,800,600,72,28),(1150,800,600,106,28),(820,800,300,50,24)):
        b=g.box(x,y,l,w,a,3);u,v=g.rot(x,y,a)
        for q in (-.62,-.12,.44):b=N(b,np.abs(u-q*l)-58)
        f=N(f,-b)
    return f
@chart(27,'A',4)
def floes(g):
    s=g.scatter(232,9000,None,30);d,i=g.cells(s);e=(d[...,1]-d[...,0])*.5
    f=44-e+8*g.noise(90)
    drop=[int(np.argmin([math.hypot(p[0]-x,p[1]-y) for p in s])) for x,y in ((1080,600),(420,420),(1740,800),(1500,260),(620,930))]
    f=np.where(np.isin(i[...,0],drop),60,f)
    return N(any_of(f,g.disc(1080,600,140)),g.oval(24,22,260)+20)
@chart(28,'C',5)
def delta(g):
    f=g.ell(900,130,240,120)
    for k,x in enumerate((130,500,900,1310,1680)):
        f=U(f,g.line([(900,150),(900+(x-900)*.28,480),(900+(x-900)*.75,860),(x,1220)],[70,60,64,84],True))
    f=U(f,g.box(900,1270,860,110,0,80))
    for y,s in ((560,.38),(840,.72),(1040,.9)):f=U(f,g.line([(900+(150-900)*s,y),(900,y+40),(900+(1670-900)*s,y)],44,True))
    f=any_of(f,g.line([(660,150),(180,330),(130,760),(140,1200)],[50,58,54,60],True),g.line([(1140,150),(1640,330),(1680,760),(1660,1200)],[50,58,54,60],True),g.disc(900,720,120))
    for x in (330,700,1110,1490):f=N(f,-g.ell(x,1275,70,26))
    return f
@chart(29,'C',5)
def bay(g):
    f=g.disc(900,760,740)+24*g.noise(260,2)
    f=N(f,-g.disc(900,1330,440))
    f=N(f,-any_of(*[g.disc(x,y,r) for x,y,r in ((900,480,74),(640,560,54),(1170,570,56),(420,800,62),(1390,800,64),(700,300,50),(1110,280,54),(330,1080,46),(1480,1080,46),(890,220,36),(560,820,40),(1240,820,42),(240,640,44),(1570,640,44),(480,400,40),(1330,420,40))]))
    return any_of(f,g.line([(270,1190),(900,1370),(1530,1190)],[56,48,56],True))
@chart(30,'A',5)
def meander(g):
    p=[(60,300),(300,180),(480,420),(420,860),(660,1050),(860,760),(820,330),(1080,150),(1290,420),(1260,850),(1500,1060),(1720,780),(1680,360),(1900,190),(2110,420)]
    f=g.line(p,[92,84,80,88,92,80,84,96,88,82,92,80,84,92,96],True)
    for a,b in (((460,600),(850,560)),((860,600),(1270,620)),((1270,640),(1710,600))):f=U(f,g.line([a,((a[0]+b[0])/2,(a[1]+b[1])/2+44),b],52,True))
    f=any_of(f,g.line([(1900,200),(2060,700),(1950,1050),(1520,1070)],50,True),g.line([(70,320),(110,900),(420,1080),(640,1060)],50,True),g.disc(1080,615,118))
    return f
@chart(31,'A',5)
def dunes(g):
    f=g.frame(40,300,30,280)
    for j in range(4):
        for i in range(6):
            x=130+i*400+(200 if j%2 else 0);y=170+j*288
            if abs(x-1080)<190 and abs(y-600)<190 or x>2100:continue
            r=g.rng.uniform(100,128);f=N(f,-N(g.ell(x,y,r,r*1.12),-g.ell(x+r*.62,y,r*.92,r*.86)))
    f=N(f,-g.ring(1080,600,250,26,(0,60,120,180,240,300),56,.86))
    return f
@chart(32,'D',4)
def coraltree(g):
    f=g.frame(42,220,20,240);g.warp(10,110);w=g.none(-1e3)
    def grow(x,y,a,l,r,k):
        nonlocal w
        x2,y2=x+math.cos(a)*l,y+math.sin(a)*l;w=U(w,g.line([(x,y),((x+x2)/2+l*.06,(y+y2)/2),(x2,y2)],[r,r*.86,r*.76],True))
        if k:
            for d in (-.62,.55) if k>1 else (-.75,.72):grow(x2,y2,a+d,l*.74,r*.76,k-1)
    grow(720,1820,-math.pi/2,520,46,3)
    for x,s in ((60,1),(1380,-1)):grow(x,1180,-math.pi/2+s*1.1,190,34,1);grow(x,520,-math.pi/2+s*1.35,200,34,1)
    f=N(f,-w)
    for x,y in ((330,1480),(1110,1480),(720,200),(300,860),(1140,880)):f=N(f,-g.disc(x,y,42))
    return f
@chart(33,'S',1.5)
def gear(g):
    r=np.hypot(g.x-820,g.y-800);t=np.arctan2(g.y-800,g.x-820)
    f=690+72*np.tanh(3*np.cos(t*14))-r
    f=N(f,-g.ring(820,800,470,54,(0,60,120,180,240,300),62))
    f=N(f,-g.ring(820,800,240,40,(30,150,270),60))
    for a in range(0,360,60):f=N(f,-g.disc(*pol(820,800,470,a+30),88));f=N(f,-g.disc(*pol(820,800,620,a),32))
    return N(f,-g.disc(820,800,56))
@chart(34,'S',4)
def shatter(g):
    r=np.hypot(g.x-820,g.y-800);t=(np.arctan2(g.y-800,g.x-820)+.12*np.sin(r/120))%TAU
    f=g.none();k=10
    for i in range(k):
        a=i*TAU/k+.17*math.sin(i*2.3);d=np.abs((t-a+math.pi)%TAU-math.pi)*r;f=U(f,43-d)
    for R in (240,440,650):f=U(f,40-np.abs(r*(1+.05*np.sin(t*k*.5+R))-R))
    f=U(f,150-r)
    ii=np.floor(t/TAU*k).astype(int)
    for a,lo,hi in ((1,440,650),(4,240,440),(6,440,650),(8,440,650)):f=np.where((ii==a)&(r>lo-20)&(r<hi+20),U(f,30),f)
    return N(f,g.disc(820,800,770)+20*g.noise(200))
@chart(35,'C',7)
def clearings(g):
    p=[(270,280,205),(860,230,170),(1480,290,215),(330,760,150),(920,720,235),(1530,800,170),(260,1180,180),(860,1210,170),(1470,1190,210)]
    f=any_of(*[g.disc(x,y,r)+26*g.noise(90,2) for x,y,r in p])
    for a,b in ((0,1),(1,2),(0,3),(3,4),(4,5),(2,5),(3,6),(6,7),(7,8),(5,8),(1,4),(4,7),(0,4),(4,8)):f=U(f,g.line([p[a][:2],p[b][:2]],42))
    for x,y,r in p:
        for k in range(2):f=N(f,-g.disc(x+g.rng.uniform(-.5,.5)*r,y+g.rng.uniform(-.5,.5)*r,g.rng.uniform(24,36)))
    return f
@chart(36,'B',4)
def serpent(g):
    p=[(130,900),(150,230),(400,170),(520,800),(760,930),(900,260),(1150,150),(1290,820),(1530,930),(1660,270),(1900,150),(2040,800),(2270,900)]
    f=g.line(p,[92,82,84,80,90,82,90,82,90,82,88,82,94],True)
    for a,b in (((160,540),(500,560)),((520,540),(880,560)),((900,560),(1280,520)),((1290,520),(1660,560)),((1660,540),(2040,520))):f=U(f,g.line([a,b],46))
    f=any_of(f,g.disc(1200,540,96),g.line([(2040,560),(2290,420),(2280,880)],48,True))
    return f
@chart(37,'A',1.5)
def geode(g):
    f=g.ell(1080,600,1040,565)
    for k in range(26):
        a=k*TAU/26+.05*math.sin(k*3);d=(.52 if k%3==0 else .30 if k%3==1 else .20)
        ex,ey=1080+1060*math.cos(a),600+585*math.sin(a);tx,ty=ex+(1080-ex)*d,ey+(600-ey)*d
        nx,ny=-(ty-ey),tx-ex;q=math.hypot(nx,ny);b=62 if k%3==0 else 48;nx,ny=nx/q*b,ny/q*b
        f=N(f,-g.poly([(ex+nx,ey+ny),(tx+nx*.42,ty+ny*.42),(tx+(tx-ex)*.09,ty+(ty-ey)*.09),(tx-nx*.42,ty-ny*.42),(ex-nx,ey-ny)]))
    for a in (30,150,270):f=N(f,-g.box(*pol(1080,600,215,a,.8),74,24,a+60,2))
    return f
@chart(38,'B',3)
def skeleton(g):
    f=g.frame(40,260,22,260)
    for i in range(9):
        x=520+i*205;f=N(f,-g.ell(x,540+18*math.sin(i),66,32,0))
        for s in (-1,1):
            h=390*math.sin(math.pi*(i+1.4)/11.2)
            f=N(f,-g.line([(x-10,540+s*108),(x+64,540+s*(108+h*.45)),(x+20,540+s*(108+h*.92))],[20,24,15],True))
    f=N(f,-g.ring(270,540,150,30,(0,130,230),58));f=N(f,-any_of(g.disc(250,480,26),g.disc(250,600,26)))
    return f
@chart(39,'A',5)
def crevasse(g):
    f=g.frame(38,170,24,240)
    p=[(780,-40),(900,160),(840,380),(1080,520),(1010,760),(1240,930),(1190,1240)]
    w=g.line(p,[84,70,92,72,90,72,84])
    for x,y,a in ((880,270,14),(1045,640,-22),(1120,850,30)):w=N(w,-g.box(x,y,230,64,a,8))
    f=N(f,-w)
    for q in (((180,430),(460,520),(520,700)),((340,960),(620,900)),((560,150),(640,330)),((1500,180),(1450,420),(1640,520)),((1980,360),(1890,620)),((1480,760),(1760,840),(1800,1010)),((1430,1060),(1500,960))):f=N(f,-g.line(list(q),34))
    return f
@chart(40,'A',5)
def loops(g):
    f=g.none();g.warp(12,150)
    for cx,s in ((590,1),(1570,-1)):
        f=any_of(f,g.ring(cx,600,430,74,(),0,.98),g.ring(cx,600,190,58,(),0,.98))
        for a in (45,165,285):f=U(f,g.line([pol(cx,600,190,a),pol(cx,600,430,a+22)],50))
    f=any_of(f,g.ell(1080,600,170,250),g.line([(590,180),(1080,110),(1570,180)],52,True),g.line([(590,1020),(1080,1090),(1570,1020)],52,True))
    return N(f,-g.ell(1080,600,34,96))
@chart(41,'A',3)
def windfan(g):
    f=g.frame(40,160,14,200)
    d=np.hypot(g.x-40,g.y-1280);t=np.degrees(np.arctan2(1280-g.y,g.x-40))
    for k,R in enumerate((420,640,870,1110,1360,1630,1900)):
        w=24-np.abs(d+26*np.sin(np.radians(t*5)+k)-R)
        for q in range(3):w=N(w,np.abs(np.radians(t-(9+q*29+((k*13)%22))))*R-62)
        f=N(f,-w)
    return any_of(f,g.disc(1080,600,110))
@chart(42,'C',1.5)
def basalt(g):
    r=74;f=g.none(60.);n2=g.noise(230,1,88)
    for j in range(-1,14):
        for i in range(-1,16):
            x=i*r*1.732+(r*.866 if j%2 else 0);y=j*r*1.5
            iy,ix=int(np.clip(y/Q,0,n2.shape[0]-1)),int(np.clip(x/Q,0,n2.shape[1]-1))
            rim=min(x,y,1800-x,1440-y)<80
            if not(rim or n2[iy,ix]>.62) or math.hypot(x-900,y-720)<160:continue
            u,v=np.abs(g.x-x),np.abs(g.y-y);f=N(f,-((r*.866+1)-np.maximum(u,u*.5+v*.866)))
    return f
@chart(43,'S',1.5)
def squarespiral(g):
    # Two square cliffs, see relief.tops, with a pinwheel of walls between.
    f=g.box(820,800,770,750,0,30);w=g.none(-1e3)
    for k in range(4):
        c,s=((1,0),(0,1),(-1,0),(0,-1))[k];T=lambda x,y:(820+(x*c-y*s),800+(x*s+y*c)*.975)
        w=U(w,g.line([T(-455,-215),T(-455,455),T(-330,455)],20))
        w=U(w,g.line([T(-790,60),T(-694,60)],22))
        w=U(w,g.line([T(-170,-170),T(-170,20)],20))
    return any_of(N(f,-w),g.disc(820,800,90))
@chart(44,'B',4)
def wreck(g):
    f=g.frame(38,220,24,260)
    a=np.clip((g.x-330)/1740,0,1);half=235*np.maximum(0,np.sin(np.pi*a**1.25))**.55;hull=np.abs(np.abs(g.y-540)-half)
    w=N(30-hull,np.minimum(g.x-300,2100-g.x))
    for gx in (560,930,1290,1690):
        for s in (-1,1):w=N(w,-N(N(66-np.abs(g.x-gx-s*70),(g.y-540)*s),half+90-np.abs(g.y-540)))
    for x in (700,1110,1500):w=U(w,N(N(20-np.abs(g.x-x),half-np.abs(g.y-540)),np.abs(g.y-540-60*math.sin(x))-62))
    f=N(f,-w)
    for x,y,l,an in ((330,190,120,20),(800,170,90,-10),(1500,190,130,14),(2100,240,90,-30),(350,900,110,-24),(1000,920,120,8),(1650,900,100,-16),(2120,860,90,30)):f=N(f,-g.ell(x,y,l,40,an))
    return f
@chart(45,'A',6)
def rootnet(g):
    n=[(160,260),(560,170),(980,260),(1420,160),(1980,270),(250,660),(680,560),(1080,610),(1520,590),(1960,690),(180,1030),(600,980),(1010,1040),(1440,970),(1960,1050)]
    f=any_of(*[g.disc(x,y,88+16*(k%3)) for k,(x,y) in enumerate(n)])
    for a,b in ((0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(1,6),(6,7),(2,7),(7,8),(3,8),(8,9),(4,9),(5,10),(10,11),(11,6),(11,12),(12,7),(12,13),(13,8),(13,14),(14,9),(2,6),(8,12)):
        p,q=np.array(n[a],float),np.array(n[b],float);k=np.array([-(q-p)[1],(q-p)[0]]);s=g.rng.uniform(-.34,.34)
        f=U(f,g.line([p,p+(q-p)*.3+k*s,p+(q-p)*.7-k*s*.8,q],g.rng.uniform(38,52),True))
    return N(f,-g.disc(1080,600,0))
@chart(46,'C',4)
def lunar(g):
    f=g.frame(38,300,22,260)
    for x,y,R,gp in ((560,520,350,(30,100,190,280)),(1250,560,350,(20,120,200,310)),(900,1000,330,(60,170,250,330))):f=N(f,-g.ring(x,y,R,34,gp,66))
    for x,y,r in ((560,520,60),(1250,560,64),(900,1000,58),(900,700,44),(200,1150,60),(1600,1150,62),(900,200,46)):f=N(f,-g.disc(x,y,r))
    return f
@chart(47,'A',1.5)
def lattice(g):
    f=g.cut(1080,600,1040,560,220)
    for j in range(-4,5):
        for i in range(-7,8):
            x=1080+i*250+(125 if j%2 else 0);y=600+j*140
            d=1-(np.abs(g.x-x)/86+np.abs(g.y-y)/58);f=N(f,-d*52)
    return any_of(f,N(g.line([(330,1130),(880,700),(1280,500),(1830,70)],[78,96,96,78]),g.cut(1080,600,1040,560,220)))
@chart(48,'A',2)
def city(g):
    f=g.none(-60.)
    xs=[60,430,800,1200,1560,1880,2100];ys=[60,360,700,980,1140]
    for x in xs[1:-1]:f=U(f,46-np.abs(g.x-x-14*math.sin(x)))
    for y in ys[1:-1]:f=U(f,46-np.abs(g.y-y))
    for i in range(6):
        for j in range(4):
            x0,x1,y0,y1=xs[i]+66,xs[i+1]-66,ys[j]+66,ys[j+1]-66
            if (i*7+j*5)%4==0 or x1-x0<70 or y1-y0<70:continue
            cx,cy=(x0+x1)/2,(y0+y1)/2;f=U(f,g.box(cx,cy,(x1-x0)/2-4,(y1-y0)/2-4))
            s=(i+j)%4;d=((xs[i],cy),(xs[i+1],cy),(cx,ys[j]),(cx,ys[j+1]))
            for q in (s,(s+1+i%2)%4):f=U(f,g.line([(cx,cy),d[q]],40))
            if (x1-x0)>220 and (i+j)%2:f=N(f,-g.box(cx,cy,34,34))
    f=any_of(f,g.box(1110,530,250,150),48-np.abs(g.x-90),48-np.abs(g.x-2070),46-np.abs(g.y-90),46-np.abs(g.y-1110))
    f=N(f,-any_of(g.disc(1110,460,34),g.box(1290,620,40,26)))
    return N(f,g.box(1080,600,1040,560))
@chart(49,'S',3)
def pinwheel(g):
    f=g.disc(820,800,775)+10*g.noise(180)
    for k in range(7):
        p=[pol(820,800,r,k*360/7+(r-190)*.135) for r in (190,330,470,610,730)]
        f=N(f,-g.line(p,[24,34,36,30,20],True))
    for k in range(7):f=N(f,-g.disc(*pol(820,800,640,k*360/7+92),42))
    return N(f,-g.ring(820,800,96,20,(0,120,240),38))
@chart(50,'B',.4)
def circuit(g):
    f=g.cut(1200,540,1160,500,170)
    for cx,cy,hw,hh,c in ((1200,250,230,72,30),(520,300,96,120,44),(860,200,64,92,24),(640,640,210,40,24),(300,620,64,112,30),(930,420,62,46,16),(190,330,58,40,16),(420,900,120,40,20),(860,900,150,50,26)):
        for s in (0,1):
            x,y=(cx,cy) if not s else (2400-cx,1080-cy);f=N(f,-g.cut(x,y,hw,hh,c))
    return f

def solve(n):
    """Open mask on a one-unit grid, one connected body with no hairline neck."""
    kind,rough,fn=L[n];g=Pad(n,kind);f=fn(g);g.flat()
    f=f+rough*(.8*g.noise(38,2)+.5*g.noise(15))
    m=26
    f=all_of(f,g.x-m,g.W-m-g.x,g.y-m,g.H-m-g.y)
    f=nd.gaussian_filter(f,1.1 if rough>=2 else .5)
    v,u=np.mgrid[:g.H,:g.W].astype('f')/Q
    sea=nd.map_coordinates(f,[v,u],order=1,mode='nearest')>0
    carved=0
    for _ in range(12):
        ink=nd.distance_transform_edt(sea);spine,k=nd.label(ink>=23)
        if k==0:raise ValueError('closed')
        size=np.bincount(spine.ravel());size[0]=0;main=int(size.argmax())
        reach=nd.distance_transform_edt(spine!=main)
        rest=[i for i in range(1,k+1) if i!=main and size[i]>5200]
        if not rest:break
        # Join a cut-off room through its thinnest wall instead of losing it.
        for i in rest[:4]:
            ys,xs=np.where(spine==i);j=int(reach[ys,xs].argmin());p=(xs[j],ys[j])
            ix=nd.distance_transform_edt(spine!=main,return_indices=True)[1];q=(ix[1][p[1],p[0]],ix[0][p[1],p[0]])
            yy,xx=np.mgrid[:g.H,:g.W];d=np.array(q,float)-p;t=np.clip(((xx-p[0])*d[0]+(yy-p[1])*d[1])/max(1,d@d),0,1)
            sea|=np.hypot(xx-p[0]-d[0]*t,yy-p[1]-d[1]*t)<34;carved+=1
    keep=spine==main;sea&=nd.distance_transform_edt(~keep)<25
    lab,k=nd.label(~sea);cnt=np.bincount(lab.ravel());sea[cnt[lab]<900]=True
    sea=nd.gaussian_filter(sea.astype('f'),1.6 if rough>=2 else .8)>.5
    lab,k=nd.label(sea);c=np.bincount(lab.ravel());c[0]=0;sea=lab==c.argmax()
    return g,sea,carved
if __name__=='__main__':
    import sys
    from pathlib import Path
    from PIL import Image
    from concurrent.futures import ProcessPoolExecutor
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    ids=[int(a) for a in sys.argv[2:]] or sorted(L)
    def one(n):
        g,sea,c=solve(n);Image.fromarray(sea.astype('u1')*255).save(out/f'{n:02d}.png');return n,g.W,g.H,round(float(sea.mean()),3),c,nd.label(~sea)[1]
    import multiprocessing as mp
    with ProcessPoolExecutor(5,mp_context=mp.get_context('fork')) as ex:
        for r in ex.map(one,ids):print(*r,flush=True)
