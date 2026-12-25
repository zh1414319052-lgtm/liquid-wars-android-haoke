# SPDX-License-Identifier: GPL-3.0-or-later
"""Sculpt, light and render one wide chart in Blender. The game camera never
turns, so the picture is taken from exactly that angle and a second pass
stores how high every pixel stands. Particles are then hidden, lit and lifted
by the real terrain.
Blender -b --factory-startup --python-exit-code 1 --python realm.py -- 20 [--draft] [--save]"""
import bpy,bmesh,sys,json,math,time
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from themes import THEMES
ROOT=HERE.parents[2];TERRA=ROOT/'build'/'terra';OUT=TERRA/'shots';OUT.mkdir(parents=True,exist_ok=True)
Q=2;VIEW=62.;SE,CE=math.sin(math.radians(VIEW)),math.cos(math.radians(VIEW));BACK=math.tan(math.radians(VIEW))
MARGIN=64;PAD=92 # world units shown around the chart; cells of ground beyond it
def hexrgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)];return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c)
# ---------------------------------------------------------------- numpy bits
def blur(a,s):
    r=max(1,int(s*3));k=np.exp(-np.arange(-r,r+1)**2/(2*s*s));k/=k.sum()
    p=np.pad(a.astype('f4'),r,mode='edge');n=[p.shape[0]+2*r,p.shape[1]+2*r]
    F=np.fft.rfft(p,axis=0);kk=np.zeros(p.shape[0]);kk[:2*r+1]=k;p=np.fft.irfft(F*np.fft.rfft(np.roll(kk,-r))[:,None],p.shape[0],axis=0)
    F=np.fft.rfft(p,axis=1);kk=np.zeros(p.shape[1]);kk[:2*r+1]=k;p=np.fft.irfft(F*np.fft.rfft(np.roll(kk,-r))[None],p.shape[1],axis=1)
    return p[r:-r,r:-r].astype('f4')
def noise(shape,scale,rng,octaves=4):
    out=np.zeros(shape,'f4');amp=1.;tot=0
    for _ in range(octaves):
        h,w=int(shape[0]/scale)+3,int(shape[1]/scale)+3;g=rng.standard_normal((h,w)).astype('f4')
        y=np.arange(shape[0])/scale;x=np.arange(shape[1])/scale;j,i=y.astype(int),x.astype(int);v,u=y-j,x-i
        v=v*v*(3-2*v);u=u*u*(3-2*u);a=g[j][:,i]*(1-u)+g[j][:,i+1]*u;b=g[j+1][:,i]*(1-u)+g[j+1][:,i+1]*u
        out+=amp*(a*(1-v[:,None])+b*v[:,None]);tot+=amp*amp;amp*=.52;scale=max(1.01,scale*.5)
    return out/math.sqrt(tot)*1.4
def reach(seed,src,limit):
    """Chamfer distance to `seed` in units, and the nearest value of `src`."""
    d=np.where(seed,0.,1e6).astype('f4');v=np.where(seed,src,0).astype('f4');n=int(limit/Q)
    step=1
    for step in [1]*min(n,10)+[2]*8+[4]*8+[8]*6:
        for dy,dx in ((0,step),(0,-step),(step,0),(-step,0),(step,step),(step,-step),(-step,step),(-step,-step)):
            s=np.full_like(d,1e6);t=np.zeros_like(v)
            ya,yb=(slice(dy,None),slice(None,-dy)) if dy>0 else (slice(None,dy),slice(-dy,None)) if dy<0 else (slice(None),slice(None))
            xa,xb=(slice(dx,None),slice(None,-dx)) if dx>0 else (slice(None,dx),slice(-dx,None)) if dx<0 else (slice(None),slice(None))
            s[ya,xa]=d[yb,xb]+math.hypot(dx,dy)*Q;t[ya,xa]=v[yb,xb];m=s<d;d[m]=s[m];v[m]=t[m]
    return d,v
# ---------------------------------------------------------------- node helpers
class Nodes:
    def __init__(s,mat):
        s.mat=mat;mat.use_nodes=True;s.t=mat.node_tree;s.t.nodes.clear();s.n=0
        s.pos=s.add('ShaderNodeNewGeometry').outputs['Position']
    def add(s,kind,**kw):
        n=s.t.nodes.new(kind);n.location=(s.n%9*190,-(s.n//9)*260);s.n+=1
        for k,v in kw.items():setattr(n,k,v)
        return n
    def put(s,sock,v):
        if hasattr(v,'is_output') or isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,sock)
        else:
            try:sock.default_value=v
            except Exception:sock.default_value=(*v,1.) if len(v)==3 else v
    def math(s,op,a,b=0.,c=None,clamp=False):
        n=s.add('ShaderNodeMath',operation=op,use_clamp=clamp);s.put(n.inputs[0],a);s.put(n.inputs[1],b)
        if c is not None:s.put(n.inputs[2],c)
        return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.add('ShaderNodeMix',data_type='RGBA',blend_type=mode,clamp_factor=True);s.put(n.inputs[0],f);s.put(n.inputs[6],a if not isinstance(a,tuple) or len(a)==4 else (*a,1.));s.put(n.inputs[7],b if not isinstance(b,tuple) or len(b)==4 else (*b,1.));return n.outputs[2]
    def ramp(s,f,lo,hi,a=0.,b=1.):
        n=s.add('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');s.put(n.inputs[0],f);n.inputs[1].default_value=lo;n.inputs[2].default_value=hi;n.inputs[3].default_value=a;n.inputs[4].default_value=b;return n.outputs[0]
    def at(s,scale=(1,1,1),rot=0.,shift=(0,0,0)):
        n=s.add('ShaderNodeMapping');s.put(n.inputs[0],s.pos);n.inputs['Scale'].default_value=scale;n.inputs['Rotation'].default_value=(0,0,math.radians(rot));n.inputs['Location'].default_value=shift;return n.outputs[0]
    def noise(s,size,detail=5.,rough=.55,vec=None,warp=0.):
        n=s.add('ShaderNodeTexNoise');s.put(n.inputs['Vector'],vec if vec is not None else s.pos);n.inputs['Scale'].default_value=1./size;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=warp;return n.outputs[0]
    def cells(s,size,feature='F1',rand=1.,vec=None,out='Distance'):
        n=s.add('ShaderNodeTexVoronoi',feature=feature);s.put(n.inputs['Vector'],vec if vec is not None else s.pos);n.inputs['Scale'].default_value=1./size;n.inputs['Randomness'].default_value=rand;return n.outputs[out]
    def wave(s,size,warp=2.,detail=2.,vec=None,profile='SIN',direction='X'):
        n=s.add('ShaderNodeTexWave',wave_profile=profile,bands_direction=direction);s.put(n.inputs['Vector'],vec if vec is not None else s.pos);n.inputs['Scale'].default_value=.314/size;n.inputs['Distortion'].default_value=warp;n.inputs['Detail'].default_value=detail;return n.outputs[1]
    def brick(s,w,h,gap,rot=0.,offset=.5):
        n=s.add('ShaderNodeTexBrick',offset=offset);s.put(n.inputs['Vector'],s.at(rot=rot));n.inputs['Color1'].default_value=(.2,.2,.2,1);n.inputs['Color2'].default_value=(.9,.9,.9,1);n.inputs['Mortar'].default_value=(0,0,0,1);n.inputs['Scale'].default_value=1.;n.inputs['Mortar Size'].default_value=gap;n.inputs['Mortar Smooth'].default_value=.2;n.inputs['Brick Width'].default_value=w;n.inputs['Row Height'].default_value=h;return n.outputs[0],n.outputs[1]
    def attr(s,name):
        n=s.add('ShaderNodeAttribute',attribute_name=name);r=s.add('ShaderNodeSeparateColor');s.t.links.new(n.outputs[0],r.inputs[0]);return r.outputs
def surface(N,kind,a,b,k=1.):
    """colour, relief for bump, roughness"""
    big=N.noise(150*k,4.,.6);fine=N.noise(9*k,6.,.62);grit=N.noise(2.6,3.,.6)
    c=N.mix(N.ramp(big,.34,.66),a,b);h=N.math('MULTIPLY',fine,.7);r=.86
    if kind=='sand':
        w=N.wave(7.5*k,5.,3.,N.at(rot=24));c=N.mix(N.math('MULTIPLY',w,.30),c,tuple(v*1.5 for v in b));h=N.math('ADD',N.math('MULTIPLY',w,.9),N.math('MULTIPLY',grit,.35))
    elif kind in('rock','moss','soil'):
        e=N.cells(34*k,'DISTANCE_TO_EDGE');v=N.ramp(e,.0,.06);c=N.mix(v,N.mix(1.,c,(.42,.42,.42),'MULTIPLY'),c);c=N.mix(N.math('MULTIPLY',N.ramp(fine,.42,.68),.45),c,tuple(v*1.55 for v in b))
        h=N.math('ADD',N.math('MULTIPLY',v,.8),N.math('MULTIPLY',fine,1.6))
        if kind=='moss':g=N.ramp(N.noise(46*k,5.,.7),.47,.60);c=N.mix(g,c,N.mix(grit,tuple(v*.55 for v in b),b))
        if kind=='soil':p=N.cells(7*k);c=N.mix(N.ramp(p,.16,.30,.62,0.),c,tuple(v*1.7 for v in b));h=N.math('SUBTRACT',h,N.math('MULTIPLY',N.ramp(p,.1,.34),.8))
    elif kind in('cracked','salt','crust'):
        vec=N.at();e=N.cells((26 if kind!='salt' else 40)*k,'DISTANCE_TO_EDGE',.8);lo=N.ramp(e,.015,.07);tint=N.cells((26 if kind!='salt' else 40)*k,'F1',.8,out='Color')
        c=N.mix(.16,c,tint,'SOFT_LIGHT')
        if kind=='salt':c=N.mix(N.ramp(e,.02,.11,.75,0.),c,tuple(min(1,v*1.9) for v in b));h=N.math('ADD',N.ramp(e,.0,.12,1.3,0.),fine)
        else:c=N.mix(lo,tuple(v*.22 for v in a),c);h=N.math('ADD',N.math('MULTIPLY',lo,1.6),N.math('MULTIPLY',fine,.8))
    elif kind=='grass':
        t=N.cells(3.4*k,out='Distance');u=N.noise(30*k,5.,.65);c=N.mix(N.ramp(t,.05,.5,.55,0.),c,tuple(v*1.6 for v in b));c=N.mix(N.ramp(u,.52,.66,0.,.6),c,tuple(v*.55 for v in a));h=N.math('ADD',N.ramp(t,.0,.6,1.5,0.),grit)
    elif kind=='leaves':
        col=N.cells(5.2*k,out='Color');t=N.cells(5.2*k);hue=N.mix(col,a,b);c=N.mix(N.ramp(t,.1,.55,.0,.55),hue,tuple(v*.35 for v in a));c=N.mix(N.math('MULTIPLY',N.ramp(big,.4,.6),.5),c,tuple(v*.5 for v in a));h=N.ramp(t,.0,.6,1.4,0.)
    elif kind=='snow':
        c=N.mix(N.math('MULTIPLY',N.wave(26*k,9.,3.,N.at(rot=-18)),.30),c,b);h=N.math('MULTIPLY',N.noise(22*k,4.,.5),2.2);r=.62
    elif kind=='ice':
        e=N.cells(74*k,'DISTANCE_TO_EDGE');q=N.cells(21*k,'DISTANCE_TO_EDGE',vec=N.at(rot=31));c=N.mix(N.ramp(e,.0,.022,.9,0.),c,(.72,.88,.95));c=N.mix(N.ramp(q,.0,.02,.32,0.),c,(.6,.8,.9));h=N.math('MULTIPLY',N.noise(40*k,3.,.4),.6);r=.16
    elif kind in('slab','plate','plank'):
        w,hh,gap,rot=dict(slab=(34*k,22*k,.9,0),plate=(58*k,58*k,.8,0),plank=(70*k,9*k,.5,0))[kind];t,f=N.brick(w,hh,gap,rot,0. if kind=='plate' else .5)
        c=N.mix(.34 if kind!='plate' else .2,c,t,'OVERLAY');c=N.mix(f,c,tuple(v*.2 for v in a));c=N.mix(N.math('MULTIPLY',N.ramp(fine,.5,.72),.4),c,tuple(v*.5 for v in a));h=N.math('ADD',N.math('MULTIPLY',f,-2.),N.math('MULTIPLY',fine,.6));r=.42 if kind=='plate' else .8
    elif kind=='basalt':
        e=N.cells(22*k,'DISTANCE_TO_EDGE',.42);t=N.cells(22*k,out='Color',rand=.42);lo=N.ramp(e,.02,.09);c=N.mix(.3,c,t,'SOFT_LIGHT');c=N.mix(lo,tuple(v*.18 for v in a),c);h=N.math('ADD',N.math('MULTIPLY',lo,2.2),N.math('MULTIPLY',fine,.5));r=.7
    elif kind=='mud':
        p=N.ramp(N.noise(38*k,4.,.55),.44,.52);c=N.mix(p,tuple(v*.5 for v in a),c);h=N.math('MULTIPLY',p,1.5);r=.45
    elif kind=='circuit':
        t,f=N.brick(40,40,.5,0,0.);w=N.wave(6.5,0.,0.,profile='SIN',direction='X');u=N.wave(6.5,0.,0.,profile='SIN',direction='Y')
        sel=N.ramp(N.cells(80,out='Color',rand=1.),.46,.54);line=N.mix(sel,w,u);line=N.ramp(line,.86,.94);zone=N.ramp(N.noise(90,2.,.4),.44,.5)
        c=N.mix(N.math('MULTIPLY',N.math('MULTIPLY',line,zone),.75),c,b);h=N.math('MULTIPLY',line,.5);r=.38
    return c,h,r
def principled(N,colour,height=None,rough=.8,metal=0.,glow=None,power=0.,bump=.6,coat=0.):
    b=N.add('ShaderNodeBsdfPrincipled');o=N.add('ShaderNodeOutputMaterial');N.put(b.inputs['Base Color'],colour);N.put(b.inputs['Roughness'],rough);N.put(b.inputs['Metallic'],metal)
    b.inputs['Specular IOR Level'].default_value=.35
    if coat:b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.36
    if glow is not None:N.put(b.inputs['Emission Color'],glow);N.put(b.inputs['Emission Strength'],power)
    if height is not None:
        p=N.add('ShaderNodeBump');p.inputs['Strength'].default_value=bump;p.inputs['Distance'].default_value=1.6;N.put(p.inputs['Height'],height);N.t.links.new(p.outputs[0],b.inputs['Normal'])
    N.t.links.new(b.outputs[0],o.inputs[0]);return b
def plain(name,colour,rough=.75,metal=0.,glow=0.,vary=.25,coat=0.):
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);N=Nodes(m);f=N.noise(6.,4.,.6);i=N.add('ShaderNodeObjectInfo').outputs['Random']
    c=N.mix(N.math('MULTIPLY',i,vary*2),colour,tuple(v*.55 for v in colour));c=N.mix(N.ramp(f,.35,.7,0.,vary*1.6),c,tuple(min(1.,v*1.7) for v in colour))
    principled(N,c,f,rough,metal,colour if glow else None,glow,.5,coat);return m
# ---------------------------------------------------------------- props
def mesh(name,verts,faces,mats,index=None,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in verts],[],[tuple(map(int,f)) for f in faces]);me.update()
    for m in mats:me.materials.append(m)
    if index is not None:me.polygons.foreach_set('material_index',np.array(index,'i4'))
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    return me
class Shape:
    def __init__(s):s.v=[];s.f=[];s.m=[]
    def lathe(s,prof,n=10,m=0,at=(0,0,0),tilt=(0,0),cap=True,jag=0.,rng=None):
        k=len(s.v);ax=np.array(at,float)
        for j,(r,z) in enumerate(prof):
            for i in range(n):
                a=i*math.tau/n+(j*.0);q=r*(1+(rng.uniform(-jag,jag) if jag else 0));s.v.append((ax[0]+q*math.cos(a)+tilt[0]*z,ax[1]+q*math.sin(a)+tilt[1]*z,ax[2]+z))
        for j in range(len(prof)-1):
            for i in range(n):a=k+j*n+i;b=k+j*n+(i+1)%n;s.f.append((a,b,b+n,a+n));s.m.append(m)
        if cap:s.f.append(tuple(k+(len(prof)-1)*n+i for i in range(n)));s.m.append(m)
        return s
    def box(s,x,y,z,a,b,c,m=0,yaw=0.):
        k=len(s.v);co,si=math.cos(yaw),math.sin(yaw)
        for dz in (0,1):
            for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):u,v=u*a/2,v*b/2;s.v.append((x+u*co-v*si,y+u*si+v*co,z+dz*c))
        for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):s.f.append(tuple(k+i for i in f));s.m.append(m)
        return s
    def tube(s,pts,rad,n=7,m=0):
        k=len(s.v);p=np.array(pts,float);rad=np.broadcast_to(rad,len(p))
        for j in range(len(p)):
            t=p[min(j+1,len(p)-1)]-p[max(j-1,0)];t/=np.linalg.norm(t)+1e-9;u=np.cross(t,(0,0,1) if abs(t[2])<.9 else (1,0,0));u/=np.linalg.norm(u);w=np.cross(t,u)
            for i in range(n):a=i*math.tau/n;s.v.append(p[j]+rad[j]*(u*math.cos(a)+w*math.sin(a)))
        for j in range(len(p)-1):
            for i in range(n):a=k+j*n+i;b=k+j*n+(i+1)%n;s.f.append((a,b,b+n,a+n));s.m.append(m)
        s.f.append(tuple(k+(len(p)-1)*n+i for i in range(n)));s.m.append(m);return s
    def blob(s,x,y,z,r,m=0,rng=None,jag=.16,sub=2,flat=1.):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1.);k=len(s.v)
        for v in bm.verts:
            q=r*(1+(rng.uniform(-jag,jag) if rng is not None else 0));s.v.append((x+v.co.x*q,y+v.co.y*q,z+v.co.z*q*flat))
        for f in bm.faces:s.f.append(tuple(k+v.index for v in f.verts));s.m.append(m)
        bm.free();return s
    def bake(s,name,mats,smooth=False):return mesh(name,s.v,s.f,mats,s.m,smooth)
def prop(kind,seed,C):
    """One variant. Footprint radius and height are read back from the mesh."""
    rng=np.random.default_rng(seed*31+sum(map(ord,kind)));S=Shape();U=rng.uniform;M=lambda i,**k:plain(f'{kind}{i}',C[i%len(C)],**k)
    if kind=='boulder':
        for i in range(1+seed%3):S.blob(U(-7,7),U(-7,7),U(1,3),U(6,12),0,rng,.2,2,U(.6,.9))
        return S.bake(kind,[M(0)])
    if kind=='pebble':
        for i in range(5):S.blob(U(-7,7),U(-7,7),.2,U(.8,2.0),0,rng,.2,1,.7)
        return S.bake(kind,[M(0)])
    if kind=='pine':
        h=U(26,40);S.lathe([(1.5,0),(1.1,h*.4)],7,0)
        for j in range(6):q=j/6;r=(1-q)*h*.29+1.3;z=h*(.16+.8*q);S.lathe([(r*.35,z+h*.02),(r,z-h*.03),(r*.55,z+h*.09),(.2,z+h*.22)],11,1,cap=False,jag=.17,rng=rng)
        return S.bake(kind,[M(0),M(1,vary=.4)])
    if kind=='tree':
        h=U(15,22);S.tube([(0,0,0),(U(-1,1),U(-1,1),h*.5),(U(-2,2),U(-2,2),h)],[1.9,1.4,.8],7,0)
        for i in range(8):a=U(0,6.28);r=U(0,9);S.blob(r*math.cos(a),r*math.sin(a),h+U(-3,6),U(5.5,8.5),1,rng,.2,2,.82)
        return S.bake(kind,[M(0),M(1,vary=.45)])
    if kind=='palm':
        h=U(20,30);p=[(math.sin(q*1.2)*5,0,h*q) for q in np.linspace(0,1,6)];S.tube(p,[1.7,1.4,1.3,1.2,1.1,1.2],7,0);x,y,z=p[-1]
        for i in range(9):
            a=i*.698+U(-.2,.2);L=U(12,16);k=len(S.v)
            for j in range(6):q=j/5;w=2.5*math.sin(math.pi*min(1,q+.12))+.15;cx,cy,cz=x+math.cos(a)*L*q,y+math.sin(a)*L*q,z+4*q-11*q*q;S.v+= [(cx-math.sin(a)*w,cy+math.cos(a)*w,cz-.9),(cx,cy,cz+.5),(cx+math.sin(a)*w,cy-math.cos(a)*w,cz-.9)]
            for j in range(5):
                for u in (0,1):b=k+j*3+u;S.f.append((b,b+1,b+4,b+3));S.m.append(1)
        return S.bake(kind,[M(0),M(1,vary=.35)])
    if kind=='bamboo':
        for i in range(7):
            x,y=U(-8,8),U(-8,8);h=U(26,44);t=(U(-.1,.1),U(-.1,.1));pr=[]
            for j in range(9):z=h*j/9;pr+=[(.95,z),(.95,z+h/9-.7),(1.2,z+h/9-.3)]
            S.lathe(pr,6,0,(x,y,0),t)
            for j in range(9):
                z=h*U(.45,1.);a=U(0,6.28);L=U(4,8);k=len(S.v);bx,by=x+t[0]*z,y+t[1]*z;S.v+= [(bx,by,z),(bx+math.cos(a+.25)*L*.5,by+math.sin(a+.25)*L*.5,z+.8),(bx+math.cos(a)*L,by+math.sin(a)*L,z-1.2),(bx+math.cos(a-.25)*L*.5,by+math.sin(a-.25)*L*.5,z+.8)];S.f.append((k,k+1,k+2,k+3));S.m.append(1)
        return S.bake(kind,[M(0),M(1,vary=.4)])
    if kind=='dead':
        def limb(p,d,l,r,k):
            q=p+d*l;S.tube([p,(p+q)/2+rng.uniform(-.8,.8,3),q],[r,r*.8,r*.55],6,0)
            if k:
                for _ in range(2 if k<3 else 3):e=d+rng.uniform(-.75,.75,3);e[2]=abs(e[2])*.8+.15;limb(q,e/np.linalg.norm(e),l*.66,r*.55,k-1)
        limb(np.zeros(3),np.array([U(-.15,.15),U(-.15,.15),1.]),U(11,15),1.8,3);return S.bake(kind,[M(0)])
    if kind=='log':
        L=U(24,40);S.tube([(-L/2,0,3),(0,0,3.2),(L/2,0,2.8)],[3.4,3.1,2.6],11,0);S.tube([(L*.1,0,4),(L*.16,3,8)],[.9,.5],6,0);return S.bake(kind,[M(0),M(1)])
    if kind=='mushroom':
        for i in range(3):
            x,y=U(-7,7),U(-7,7);h=U(7,20);r=U(4.5,9.);S.lathe([(1.7,0),(1.1,h*.6),(1.5,h)],9,0,(x,y,0));S.lathe([(r*.94,h-1.),(r,h),(r*.86,h+r*.3),(r*.5,h+r*.52),(.2,h+r*.6)],16,1,(x,y,0))
        return S.bake(kind,[M(0),M(1,glow=.9,rough=.45)],True)
    if kind in('crystal','shard'):
        for i in range(5 if kind=='crystal' else 3):
            a=U(0,6.28);r=U(0,6);h=U(11,30);w=U(2.,4.6);t=(math.cos(a)*U(.05,.5),math.sin(a)*U(.05,.5));S.lathe([(w*.8,0),(w,h*.12),(w*.9,h*.74),(.1,h)],6 if kind=='crystal' else 4,i%2,(r*math.cos(a),r*math.sin(a),-1),t)
        return S.bake(kind,[M(0,rough=.12,glow=.12,coat=.6),M(1,rough=.12,glow=.05,coat=.6)])
    if kind=='spike':
        for i in range(3):h=U(14,34);w=U(4,7);S.lathe([(w,0),(w*.62,h*.22),(w*.36,h*.55),(w*.14,h*.86),(.1,h)],10,0,(U(-7,7),U(-7,7),-1),jag=.14,rng=rng)
        return S.bake(kind,[M(0)],True)
    if kind=='column':
        h=U(16,34);S.box(0,0,0,11,11,2.4);S.lathe([(4.2,2.4),(3.8,4),(3.5,h-3),(4.4,h-1.4)],14,0);
        if seed%2:S.box(0,0,h-1.4,10,10,2.6)
        return S.bake(kind,[M(0)])
    if kind=='house':
        a,b,h=U(20,34),U(18,28),U(12,26);S.box(0,0,0,a,b,h,0);S.box(0,b/2-1,h,a,2,U(2,6),0);S.box(-a/2+1,0,h,2,b,U(2,6),0);S.box(a/2-1,-b*.2,h,2,b*.5,U(1,5),0);S.box(U(-4,4),U(-3,3),h,U(5,9),U(5,9),U(2,5),1)
        for i in range(3):S.box(-a/2+a*(i+.7)/3.4,-b/2-.15,h*.42,2.6,.4,4.2,2)
        return S.bake(kind,[M(0),M(1),M(2,glow=1.6)])
    if kind=='coral':
        def arm(p,d,l,r,k):
            q=p+d*l;S.tube([p,q],[r,r*.8],7,seed%2);S.blob(*q,r*.86,seed%2,rng,.05,1)
            if k:
                for _ in range(3):e=d+rng.uniform(-.8,.8,3);e[2]=abs(e[2])+.25;arm(q,e/np.linalg.norm(e),l*.7,r*.76,k-1)
        arm(np.zeros(3),np.array([0,0,1.]),U(5,8),2.1,3);return S.bake(kind,[M(0,rough=.6),M(1,rough=.6)],True)
    if kind=='brain':
        S.blob(0,0,2,U(7,12),0,rng,.05,3,.7);return S.bake(kind,[M(0,rough=.6)],True)
    if kind=='tuft':
        for i in range(16):
            x,y=U(-4,4),U(-4,4);a=U(0,6.28);h=U(1.8,4.2);k=len(S.v);S.v+=[(x-.35*math.sin(a),y+.35*math.cos(a),0),(x+.35*math.sin(a),y-.35*math.cos(a),0),(x+math.cos(a)*h*.5,y+math.sin(a)*h*.5,h)];S.f.append((k,k+1,k+2));S.m.append(0)
        return S.bake(kind,[M(0,vary=.4)])
    if kind=='flower':
        for i in range(9):x,y=U(-6,6),U(-6,6);S.lathe([(.18,0),(.18,1.3)],4,1,(x,y,0));S.blob(x,y,1.6,U(.7,1.2),0,rng,.1,1,.7)
        return S.bake(kind,[M(0,vary=.35),M(1)])
    if kind=='cactus':
        h=U(14,24);S.tube([(0,0,0),(0,0,h*.5),(0,0,h)],[2.5,2.7,1.9],9,0);S.tube([(0,0,h*.42),(5,0,h*.45),(5.6,0,h*.8)],[1.6,1.7,1.3],8,0);S.tube([(0,0,h*.3),(-4.6,1,h*.33),(-5,1,h*.62)],[1.5,1.6,1.2],8,0);return S.bake(kind,[M(0)],True)
    if kind=='rib':
        L=U(22,32);S.tube([(L*.52*math.cos(a),0,L*1.0*math.sin(a)-1) for a in np.linspace(.05,2.4,11)],np.linspace(2.3,.8,11),8,0);return S.bake(kind,[M(0,rough=.6)],True)
    if kind=='crate':
        for i in range(3):S.box(U(-6,6),U(-5,5),0 if i<2 else 7.,U(6,8),U(6,8),7,i%2,U(0,1.5))
        return S.bake(kind,[M(0),M(1)])
    if kind=='chip':
        a,b=U(20,40),U(18,30);S.box(0,0,1.2,a,b,U(5,9),0)
        for i in range(int(a/4)):
            for q in (-1,1):S.box(-a/2+2+i*4,q*(b/2+1.4),0,1.6,3.2,2.2,1)
        S.box(-a*.3,b*.25,8.4,3,3,.9,2);return S.bake(kind,[M(0,rough=.35),M(1,metal=.9,rough=.3),M(2,glow=5.)])
    if kind=='cap':
        for i in range(3):x=(i-1)*9;h=U(12,22);S.lathe([(3.9,0),(3.9,h-.8),(3.4,h)],18,0,(x,0,0));S.lathe([(3.95,h*.62),(3.95,h*.72)],18,2,(x,0,0),cap=False)
        return S.bake(kind,[M(0,rough=.3,metal=.4),M(1),M(2,glow=5.)])
    if kind=='mast':
        h=U(34,52);S.tube([(0,0,0),(1,0,h*.5),(3,0,h)],[1.9,1.5,.9],8,0);S.tube([(-10,0,h*.62),(13,1,h*.66)],[.8,.7],6,0);return S.bake(kind,[M(0)])
    if kind=='rail':
        L=44
        for q in (-3,3):S.box(0,q,1.1,L,.9,1.1,1)
        for i in range(9):S.box(-L/2+2.5+i*4.9,0,.2,2.1,10,1.,0)
        return S.bake(kind,[M(0),M(1,metal=.9,rough=.35)])
    if kind=='lamp':
        S.lathe([(1.,0),(.7,1),(.55,13)],7,0);S.lathe([(1.6,13),(1.9,15.5),(.4,17)],8,1);return S.bake(kind,[M(0),M(1,glow=14.)])
    if kind=='reed':
        for i in range(12):x,y=U(-5,5),U(-5,5);h=U(8,15);S.tube([(x,y,0),(x+U(-1,1),y+U(-1,1),h)],[.35,.2],4,0);S.lathe([(.7,h-3),(.7,h)],6,1,(x,y,0)) if i%3==0 else None
        return S.bake(kind,[M(0,vary=.4),M(1)])
    raise KeyError(kind)
# ---------------------------------------------------------------- the terrain
def sculpt(n,T,rng):
    d=np.load(TERRA/f'wide{n:02d}.npz');z,wall=d['z'],d['wall'];rec=json.loads((TERRA/f'wide{n:02d}.json').read_text());W,H=rec['size']
    p=PAD;pad=lambda a,m='edge':np.pad(a,p,mode=m)
    z=pad(z);wall=np.pad(wall,p,constant_values=True);level=pad(d['level']);free=~wall
    gy,gx=np.gradient(z,Q);slope=np.hypot(gx,gy)
    rock=np.pad(d['rock'],p,constant_values=True)&wall
    dist,floor=reach(free,z,140)
    lost=wall&~rock&(slope<.45)&(dist>16);rock|=lost
    floor=np.where(free,z,np.where(dist>10,blur(floor,9.),floor))
    kind=T['wall'];h=z.copy();big=noise(z.shape,60,rng);mid=noise(z.shape,18,rng);small=noise(z.shape,5,rng,3)
    liquid=np.zeros_like(z)
    q=np.maximum(0,dist-1.)
    if kind in('sea','lava','swamp'):
        t=np.clip((dist-3+mid*2.2)/9,0,1);t=t*t*(3-2*t);h=np.where(rock,floor*(1-t)+(-8.)*t,h);liquid=np.where(rock,np.clip(t*1.3-.3,0,1),0)
        isle=T.get('isles',0.)
        if isle:
            m=rock&(dist>44)&(big>1.55-isle);e,_=reach(~m,z,60);k=np.clip(e/12,0,1);h=np.where(m,-8+k*(10+8*mid),h);liquid=np.where(m,1-np.clip(e/5,0,1),liquid)
    elif kind=='chasm':h=np.where(rock,floor-np.minimum(170,np.maximum(0,q-2)*(6+2.*mid)),h)
    else:
        top,cap,lump=T.get('high',(16,44,10))
        if kind=='mesa':r=top+np.minimum(cap-top,np.floor(q/17+.35*mid)*13)+lump*.35*mid
        elif kind=='peak':r=top*.5+np.minimum(cap,q**.86*1.25)*(1+.32*mid)+lump*.5*big
        elif kind=='dune':r=np.minimum(cap,q*.55)*(1+.25*big)
        elif kind=='basalt':
            c=15.;yy,xx=np.mgrid[:z.shape[0],:z.shape[1]]*Q;j=np.round(yy/(c*.866));i=np.round((xx-(j%2)*c/2)/c);ix=(np.clip(j*c*.866/Q,0,z.shape[0]-1)).astype(int),(np.clip((i*c+(j%2)*c/2)/Q,0,z.shape[1]-1)).astype(int);r=top+np.floor(np.minimum(cap,q[ix]*.9)/5+big[ix]*1.6+rng.uniform(0,2,(99999,))[((i*73856+j*19349)%99999).astype(int)])*5
        elif kind=='block':r=np.full_like(z,top)+small*.2
        else:r=top+np.minimum(cap-top,q*.8)*(1+.25*mid)+lump*.4*mid
        h=np.where(rock,np.maximum(h,floor+np.maximum(5.,r)),h)
    # Open ground breathes a little; the rules use the smooth version.
    h=h+np.where(free,(mid*.35+small*.18)*T.get('bumpy',1.),0)
    cliff=wall&~rock;h=h+np.where(cliff,small*1.5+mid*1.2,0)
    lim=np.full_like(h,1e5);lim[free]=h[free]
    for r in range(1,len(lim)):lim[r]=np.where(free[r],h[r],np.minimum(lim[r-1]+BACK*Q*.97,1e5))
    h=np.minimum(h,lim)
    return dict(z=z,h=h,free=free,rock=rock,cliff=cliff,dist=dist,floor=floor,level=level,lim=lim,slope=slope,liquid=liquid,big=big,W=W,H=H,rec=rec)
def ground(n,T,G):
    h=G['h'];hh,ww=h.shape;o=PAD*Q
    ys,xs=np.mgrid[:hh,:ww].astype('f4')*Q-o
    v=np.stack([xs,-ys,h],-1).reshape(-1,3).astype('f4');i=np.arange(hh*ww).reshape(hh,ww);f=np.stack([i[1:,:-1],i[1:,1:],i[:-1,1:],i[:-1,:-1]],-1).reshape(-1,4)
    me=bpy.data.meshes.new('Terrain');me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype('i4'));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i4'));me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update()
    rim=np.clip((h-blur(h,3.2))/6,-1,1)
    ramp=np.clip((G['slope']-.12)/.1,0,1)*G['free'];ramp=blur(ramp,1.2)
    def attr(name,*c):
        a=me.color_attributes.new(name,'FLOAT_COLOR','POINT');q=np.ones((hh*ww,4),'f4')
        for k,x in enumerate(c):q[:,k]=np.clip(x,0,1).ravel()
        a.data.foreach_set('color',q.ravel())
    attr('Zone',blur(G['cliff'].astype('f4'),.7),blur(G['rock'].astype('f4'),.7),ramp)
    attr('Form',np.maximum(0,rim),np.maximum(0,-rim),np.clip(G['z']/108,0,1))
    attr('Wet',G['liquid'],np.clip(G['dist']/120,0,1),np.where(G['free'],1,0))
    ob=bpy.data.objects.new('Terrain',me);bpy.context.scene.collection.objects.link(ob)
    m=bpy.data.materials.new('Ground');N=Nodes(m);cl,rk,rp=N.attr('Zone')[:3];up,dn,tier=N.attr('Form')[:3];wet,far,_=N.attr('Wet')[:3]
    C=lambda k:tuple(map(hexrgb,T[k][-2:]))
    kf=T['floor'][0];a,b=C('floor');fc,fh,fr=surface(N,kf,a,b,T.get('scale',1.))
    if 'top' in T:
        ka=T['top'][0];a2,b2=C('top');tc,th,tr=surface(N,ka,a2,b2,T.get('scale',1.));s=N.ramp(tier,.16,.30);fc=N.mix(s,fc,tc);fh=N.math('ADD',N.math('MULTIPLY',fh,N.math('SUBTRACT',1.,s)),N.math('MULTIPLY',th,s))
    # Each storey is a shade lighter, so height reads at a glance.
    fc=N.mix(N.ramp(tier,.05,.8,0.,.26),fc,(1.,.95,.86),'SOFT_LIGHT')
    sep=N.add('ShaderNodeSeparateXYZ');N.put(sep.inputs[0],N.pos);zz=sep.outputs[2]
    # Ramps are cut into broad shallow steps.
    saw=N.math('FRACT',N.math('DIVIDE',zz,3.));tread=N.math('MULTIPLY',N.math('GREATER_THAN',saw,.80),rp);fc=N.mix(N.math('MULTIPLY',rp,.32),fc,tuple(min(1.,v*1.5) for v in hexrgb(T['cliff'][1])));fc=N.mix(N.math('MULTIPLY',tread,.55),fc,tuple(v*.35 for v in hexrgb(T['cliff'][0])));fh=N.math('SUBTRACT',fh,N.math('MULTIPLY',tread,2.))
    c0,c1=map(hexrgb,T['cliff']);bed=N.math('ADD',zz,N.math('MULTIPLY',N.noise(40,4.,.6),16.));band=N.math('SINE',N.math('MULTIPLY',bed,.75));crack=N.cells(13,'DISTANCE_TO_EDGE',vec=N.at((1,1,.22)))
    cc=N.mix(N.ramp(band,-.5,.6),c0,c1);cc=N.mix(N.ramp(N.noise(7,5.,.65),.4,.7,0.,.5),cc,tuple(v*.45 for v in c0));cc=N.mix(N.ramp(crack,.0,.06,.7,0.),cc,tuple(v*.2 for v in c0));ch=N.math('ADD',N.math('MULTIPLY',band,.9),N.math('ADD',N.ramp(crack,0.,.1,0.,1.6),N.math('MULTIPLY',N.noise(6,5.,.6),2.)))
    rkk=T['rock'][0];r0,r1=C('rock');rc,rh,rr=surface(N,rkk,r0,r1,T.get('scale',1.)*1.2)
    steep=N.add('ShaderNodeSeparateXYZ');N.put(steep.inputs[0],N.t.nodes[0].outputs['True Normal']);side=N.ramp(steep.outputs[2],.55,.80,1.,0.)
    if T['wall'] not in('sea','lava','swamp'):rc=N.mix(side,rc,cc);rh=N.math('ADD',N.math('MULTIPLY',rh,N.math('SUBTRACT',1.,side)),N.math('MULTIPLY',ch,side))
    col=N.mix(cl,fc,cc);col=N.mix(rk,col,rc);hg=N.math('ADD',N.math('MULTIPLY',fh,N.math('SUBTRACT',1.,cl)),N.math('MULTIPLY',ch,cl));hg=N.math('ADD',N.math('MULTIPLY',hg,N.math('SUBTRACT',1.,rk)),N.math('MULTIPLY',rh,rk))
    col=N.mix(N.math('MULTIPLY',up,.55),col,tuple(min(1.,v*2.4+.05) for v in c1));col=N.mix(N.math('MULTIPLY',dn,.5),col,(.02,.02,.025))
    glow=None;power=0.;rough=N.math('MAXIMUM',N.math('MULTIPLY',rp,.85),N.math('MAXIMUM',N.math('MULTIPLY',cl,.85),fr))
    if T['wall'] in('sea','swamp'):
        w0,w1=map(hexrgb,T['water']);wc=N.mix(N.ramp(far,.03,.42),w1,w0);foam=N.ramp(N.math('ADD',N.math('ABSOLUTE',N.math('SUBTRACT',far,.115)),N.math('MULTIPLY',N.noise(16,4.,.6),.05)),.018,.045,.62,0.)
        if T['wall']=='sea':wc=N.mix(foam,wc,(.75,.9,.92))
        wv=N.noise(13,3.,.5,N.at((1,1.7,1)),.6);wc=N.mix(N.ramp(wv,.56,.70,0.,.22),wc,tuple(min(1,v*2.2) for v in w1));col=N.mix(wet,col,wc);hg=N.math('ADD',N.math('MULTIPLY',hg,N.math('SUBTRACT',1.,wet)),N.math('MULTIPLY',N.math('MULTIPLY',wv,1.5),wet));wr=N.ramp(wet,.3,.9);rough=N.math('ADD',N.math('MULTIPLY',rough,N.math('SUBTRACT',1.,wr)),N.math('MULTIPLY',wr,.12))
    elif T['wall']=='lava':
        w0,w1=map(hexrgb,T['water']);e=N.cells(46,'DISTANCE_TO_EDGE');vein=N.math('ADD',e,N.math('MULTIPLY',N.noise(20,5.,.6),.22));hot=N.ramp(vein,.10,.24,1.,0.);shore=N.ramp(far,.05,.13,1.,0.);hot=N.math('MAXIMUM',hot,shore);col=N.mix(wet,col,w0);glow=N.mix(hot,w0,w1);power=N.math('MULTIPLY',N.math('MULTIPLY',hot,wet),T.get('heat',4.))
    if T['wall']=='chasm':
        # The bottom falls away into the dark, so the brink reads as a brink.
        col=N.mix(N.ramp(zz,-150.,-6.,.94,0.),col,tuple(v*.10 for v in r0))
    if T.get('glow') and T['wall'] not in('sea','swamp','lava'):
        g=hexrgb(T['glow'][0]);glow=g
        if len(T['glow'])>4:lit=N.math('MULTIPLY',N.brick(T['glow'][2],T['glow'][2]*.7,.9,0.,0.)[1],T['glow'][1])
        else:lit=N.ramp(N.cells(T['glow'][2],'DISTANCE_TO_EDGE'),.0,.03,T['glow'][1],0.)
        power=N.math('MULTIPLY',lit,rk if T['glow'][3]=='rock' else N.math('SUBTRACT',1.,rk))
    principled(N,col,hg,rough,T.get('metal',0.),glow,power,T.get('bump',.75),T.get('coat',0.));me.materials.append(m)
    return ob
def scatter(T,G,rng):
    """Props on solid ground, along the foot of cliffs, and flat litter on
    the open floor that never looks like something to walk around."""
    root=bpy.data.collections.new('Dressing');bpy.context.scene.collection.children.link(root);o=PAD*Q;hh,ww=G['h'].shape;count=0
    W,H=G['W'],G['H'];taken=np.zeros((hh,ww),bool)
    mx,my=G['rec']['points'][7];yy,xx=np.mgrid[:hh,:ww]*Q-o;taken|=np.hypot(xx-mx,yy-my)<30
    for kind,where,gap,size,*cols in T['props']:
        variants=[]
        for s in range(4):
            me=prop(kind,s,[hexrgb(c) for c in cols]);c=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',c);c=c.reshape(-1,3);variants.append((me,float(np.hypot(c[:,0],c[:,1]).max()),float(c[:,2].max())))
        dd=G['dist'];dry=G['liquid']<.05
        zone={'rock':G['rock']&(dd>9)&dry,'deep':G['rock']&(dd>30)&dry,'edge':G['rock']&(dd>4)&(dd<20)&dry,'sea':(G['liquid']>.8)&(dd>16),'floor':G['free'],'isle':G['rock']&dry&(dd>40),'top':G['free']&(G['level']>0)}[where]
        ys,xs=np.where(zone)
        if not len(ys):continue
        pick=rng.permutation(len(ys));cell={};made=0;limit=int(len(ys)*Q*Q/(gap*gap)*1.3)+3
        for q in pick[:min(len(pick),60000)]:
            y,x=ys[q],xs[q];X,Y=x*Q-o,y*Q-o
            if not(-50<X<W+50 and -50<Y<H+50) or taken[y,x]:continue
            if where!='floor' and G['big'][y,x]<T.get('clump',-9):continue
            k=(int(X//gap),int(Y//gap))
            if any((X-u)**2+(Y-v)**2<gap*gap for a in(-1,0,1) for b in(-1,0,1) for u,v in cell.get((k[0]+a,k[1]+b),())):continue
            me,rad,tall=variants[int(rng.integers(4))];sc=size*rng.uniform(.75,1.25);r=int(rad*sc*.6/Q)+1
            if where in('floor','top'):
                if not G['free'][max(0,y-r):y+r+1,max(0,x-r):x+r+1].all():continue
            else:
                room=(G['lim'][max(0,y-r):y+1,max(0,x-r):x+r+1].min()-G['h'][y,x]);
                if tall*sc>room:sc=room/tall
                if sc<size*.42:continue
                if rad*sc>G['dist'][y,x]+4:sc=min(sc,(G['dist'][y,x]+4)/rad)
                if sc<size*.42:continue
            ob=bpy.data.objects.new(kind,me);ob.location=(X,-Y,G['h'][y,x]-.4*sc);ob.rotation_euler=(rng.uniform(-.06,.06),rng.uniform(-.06,.06),rng.uniform(0,6.28) if kind!='rail' else 0);ob.scale=(sc,sc,sc);root.objects.link(ob);cell.setdefault(k,[]).append((X,Y));made+=1
            if made>=min(limit,2600):break
        count+=made
    return count
def landmark(n,G):
    f=sorted((HERE/'scenes_v1').glob(f'{n:02d}_*.blend'))
    if not f:return
    with bpy.data.libraries.load(str(f[0])) as (src,dst):dst.objects=[o for o in src.objects if o in('Monument','AxleX','AxleY','AxleZ')]
    obs=[o for o in dst.objects if o];base=next(o for o in obs if o.name.startswith('Monument'))
    for o in obs:bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update();c=np.array([base.matrix_world@Vector(v) for v in base.bound_box]);mid=(c.min(0)+c.max(0))/2;zlow=c[:,2].min()
    x,y=G['rec']['points'][7];i,j=int(x/Q)+PAD,int(y/Q)+PAD;zz=float(np.median(G['h'][j-4:j+5,i-4:i+5]));room=float(G['lim'][max(0,j-12):j+1,i-12:i+13].min()-zz)
    tall=c[:,2].max()-zlow;s=min(1.7,max(.7,(room+46)/tall));M=Matrix.Translation((x,-y,zz-1))@Matrix.Scale(s,4)@Matrix.Translation((-mid[0],-mid[1],-zlow))
    for o in obs:o.parent=None if o.parent not in obs else o.parent;o.matrix_world=M@o.matrix_world;o.hide_render=False;o.hide_set(False)
def studio(T,W,H,width):
    sc=bpy.context.scene;sc.render.engine='CYCLES';cy=sc.cycles;cy.device='GPU'
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
    for d in p.devices:d.use=d.type=='METAL'
    cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=5;cy.diffuse_bounces=3;cy.glossy_bounces=2;cy.caustics_reflective=False;cy.caustics_refractive=False;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.02
    try:cy.denoising_use_gpu=True
    except Exception:pass
    sun=bpy.data.lights.new('Sun','SUN');sun.energy=T.get('sun',4.2);sun.angle=math.radians(2.6);sun.color=T.get('light',(1.,.93,.82));o=bpy.data.objects.new('Sun',sun);sc.collection.objects.link(o)
    # From the upper left, low enough for every storey to throw a clear shadow.
    d=Vector((.62,-.55,-.78));o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    w=bpy.data.worlds.new('Sky');sc.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(*T.get('sky',(.42,.55,.78)),1);b.inputs[1].default_value=T.get('fill',.62)
    cam=bpy.data.cameras.new('Fixed');cam.type='ORTHO';cam.clip_end=9000;cam.clip_start=1;c=bpy.data.objects.new('Fixed',cam);sc.collection.objects.link(c);sc.camera=c
    a=W+2*MARGIN;b=H*SE+2*MARGIN;pw=min(width,int(a*2)) if width>2000 else width;ph=int(round(pw*b/a));pw-=pw%4;ph-=ph%4
    # Screen down is chart y * sin(E) minus height * cos(E).
    mid=Vector((W/2,-H/2,0));back=Vector((0,-CE,SE));c.location=mid+back*3000;c.rotation_euler=(math.radians(90-VIEW),0,0);cam.ortho_scale=max(a,b);cam.sensor_fit='AUTO'
    sc.render.resolution_x,sc.render.resolution_y=pw,ph;sc.render.resolution_percentage=100;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=T.get('expose',0.);sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
    return a,b
def main():
    argv=sys.argv[sys.argv.index('--')+1:];draft='--draft' in argv;save='--save' in argv;ids=[int(a) for a in argv if a.isdigit()]
    for n in ids:
        t0=time.time();T=THEMES[n];rng=np.random.default_rng(4001+n)
        bpy.ops.wm.read_factory_settings(use_empty=True);G=sculpt(n,T,rng);ground(n,T,G);k=scatter(T,G,rng);landmark(n,G);a,b=studio(T,G['W'],G['H'],1500 if draft else 4096);sc=bpy.context.scene;t1=time.time()
        if save:bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'scenes'/f'{n:02d}_wide.blend'),compress=True)
        sc.cycles.samples=24 if draft else 72;sc.render.filepath=str(OUT/f'{n:02d}{"_draft" if draft else ""}.png');bpy.ops.render.render(write_still=True);t2=time.time()
        # Second exposure: the height of each pixel, in 1/256 of 192 units above -64.
        m=bpy.data.materials.new('Height');N=Nodes(m);s=N.add('ShaderNodeSeparateXYZ');N.put(s.inputs[0],N.pos);v=N.math('DIVIDE',N.math('ADD',s.outputs[2],64.),192.,clamp=True);e=N.add('ShaderNodeEmission');N.put(e.inputs[0],v);o=N.add('ShaderNodeOutputMaterial');N.t.links.new(e.outputs[0],o.inputs[0])
        sc.view_layers[0].material_override=m;sc.cycles.samples=1;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.pixel_filter_type='BOX';sc.cycles.max_bounces=0;sc.view_settings.view_transform='Raw';sc.view_settings.exposure=0;sc.render.resolution_percentage=50;sc.render.image_settings.color_mode='BW';sc.render.image_settings.color_depth='16'
        if not draft:sc.render.filepath=str(OUT/f'{n:02d}_height.png');bpy.ops.render.render(write_still=True)
        np.savez_compressed(TERRA/f'form{n:02d}.npz',h=G['h'].astype('f4'),z=G['z'].astype('f4'),free=G['free'])
        (OUT/f'{n:02d}.json').write_text(json.dumps(dict(span=[a,b],margin=MARGIN,view=VIEW)))
        print(f'REALM {n:02d} props {k} build {t1-t0:.0f}s render {t2-t1:.0f}s height {time.time()-t2:.0f}s',flush=True)
main()
