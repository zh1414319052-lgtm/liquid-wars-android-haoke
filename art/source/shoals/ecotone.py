# SPDX-License-Identifier: GPL-3.0-or-later
"""Regional geology, vegetation, materials and hand-fitted mechanical details.
Units shared with the physics raster. Sculpt every hill on the blocked side
of the illuminated line. A fitted point light strip follows the shoreline."""
from sculpture import *
import groves
import numpy as np
def hexcol(c):return bytes(int(max(0,min(255,v))) for v in c).hex()
def weather(key):
 if key in (2,23,35,43,50,54):return 'winter'
 if key in (1,13,16,24,39,49,51,52):return 'badlands'
 if key in (3,26,44,53):return 'hot'
 if key in (4,7,10,17,20,21,30,36,38,56):return 'garden'
 if key in (5,12,15,29,33,48,57,58):return 'mineral'
 if key in (11,14,19,32,37,40,55,60):return 'estuary'
 return 'valley'
def light(r):
 # Complementary kick and side boxes keep the correct metal response in
 # the reflected part of the titanium. Preserve the same value range.
 return {
 'winter':('a3c6ff','92daff','32bbf5','a1ebfd'),
 'badlands':('ffd3ac','ff765e','609fe4','fed480'),
 'hot':('b896cb','ff4e22','ff6c34','ffae6d'),
 'garden':('b6d8c5','ffc390','5ac1ad','a2dfaf'),
 'mineral':('97adff','f872df','7c8cfb','acfff9'),
 'estuary':('a8dbfb','ffa76c','39c7d6','a2e1ec'),
 'valley':('aeb8ef','ffdb90','64ade1','82dbe4')}[weather(r['key'])]
def materials(ax,r,mats):
 floor,edge,c,t,L,trim=palette(r)
 climate=weather(r['key'])
 value=tilt(mix(floor,col('1a2843'),.50),1.02)
 peak=mix(value,edge,.42)
 if climate in ('hot','garden','badlands'):value=tilt(value,1.12);peak=tilt(peak,1.23)
 deck=[(.24,hexcol(tilt(value,.61))),(.505,hexcol(value)),(.77,hexcol(peak))]
 mats[18]=ax.mottled('Anodised titanium',deck,.023,.065,2.7,rough=.36,metal=.55,coat=.081)
 grain(ax,mats[18],r)
 track=col({'winter':'64dbfa','badlands':'ec9642','hot':'ff5822','garden':'5ff5b4','valley':'75eefd',
            'mineral':'d56dff','estuary':'6ff7e5'}[climate])
 tint=hexcol(mix(track,trim,.18))
 redge=hexcol(mix(edge,c,.36))
 # Dedicated stock for the crown only. The terminal lacquer is independent.
 mats.append(ax.mat('Flux filament',tint,.245,.42,.12,e=1.12))
 mats.append(ax.mat('Cast rim',redge,.415,.5,.085))
 mats.append(ax.mat('Inlaid stripe',hexcol(tilt(t,.56)),.398,.46,.07,e=.125))
 return [2,4,len(mats)-3,20,len(mats)-1,len(mats)-2,13]

def landscape(r,room,occupied):
 """Triangulated, broken relief, minimum signed clearance and local floors for props."""
 tag=r['key'];seed=tag*177+182
 climate=weather(tag)
 floor,edge,c,t,L,trim=palette(r)
 x0,z0=r['points'][7]
 rng=np.random.default_rng(seed)
 def margin(x,z):
  u=np.clip(x,0,1199).astype(int);v=np.clip(z,0,719).astype(int)
  return np.hypot(x-u,z-v)+room[v,u]
 def grade(x,z):
  sky=np.hypot(x-x0,z-z0)-42
  for a,b,rad in occupied:sky=np.minimum(sky,np.hypot(x-a,z-b)-rad*.91)
  return np.minimum(margin(x,z)-8,sky)
 def base(x,z):
  rough=(np.sin(x*.076+z*.023+tag)*np.cos(z*.063)*.19+np.sin(.134*z-x*.095)*.098+
       np.cos(.029*z+x*.013)*.21+np.cos(.051*z+x*.033)*.15+.56)
  inland=grade(x,z)
  return 8.29+np.clip((inland-2)/27,0,1)*(11+np.clip(rough,0,1)*27.)
 # Indexed, jittered diagonal grid. Side walls stay under the dark cast rim.
 z,x=np.mgrid[-137:875:9.7,-289:1502:9.7]
 sy,sx=z.shape
 ix=np.arange(sx*sy).reshape(z.shape)[:-1,:-1].ravel()
 x=x.ravel()+rng.uniform(-2.94,2.94,z.size);z=z.ravel()+rng.uniform(-2.94,2.94,z.size)
 i1=ix+1;i2=ix+sx;i3=i2+1
 a=np.vstack((np.c_[ix,i2,i3],np.c_[ix,i3,i1]))
 b=np.vstack((np.c_[ix,i2,i1],np.c_[i1,i2,i3]))
 triangles=np.where(np.tile(rng.random(len(ix))>.5,2)[:,None],a,b)
 away=grade(x,z);clear=margin(x,z)
 height=base(x,z)+rng.uniform(-3.5,4.4,len(x))*np.clip(away/21,0,1)
 height=np.where(away<2.25,6.75,height)
 valid=np.min(clear[triangles],axis=1)>3.31
 keep=valid&(np.max(height[triangles],axis=1)>8.5)
 ids,fd=np.unique(triangles[keep],return_inverse=True)
 depth=np.clip((height-10)*.0315,0,1)
 frost=np.clip(depth*1.15+np.sin(.09*x+.072*z)*.14-.07,0,1)
 if climate=='winter':frost=np.clip((frost-.56)*3.5,0,1)
 elif climate=='hot':frost*=.46
 elif climate=='mineral':frost*=.74
 elif tag in (20,17,30,38,10,21,4,56):t=mix(t,L,.59)
 grain=np.clip(.96+rng.normal(0,.057,len(x)),.82,1.08)
 shoulder=mix(c,col('23304a'),.34)
 if climate=='winter':
  shoulder=mix(c,col('134565'),.41)
  t=mix(t,col('b0d4e0'),.62)
 paint=(np.outer(frost,t)+np.outer(1-frost,shoulder))*grain[:,None]
 dim=.45+.55*(1.-np.clip((clear-31)/210.,0,1))
 paint*=dim[:,None]*(.54+.46*np.clip((height-7.)*.067,0,1))[:,None]
 hill=np.c_[x,-z,height][ids]
 return hill,fd.reshape(-1,3),paint[ids],grade,base,margin
def outposts(r,grade,base,margin):
 key=r['key'];climate=weather(key);winter=climate=='winter'
 floor,edge,c,t,leaf,trim=palette(r)
 rnd.seed(key*10157+1891)
 chips,forest,emit=B(),B(),B()
 cluster=[];draw=key if key!=2 else 35
 if key==60:draw=14
 # Small carved rock clusters more concentrated around the navigable edge.
 for _ in range(2000):
  x=R(-243,1443);z=R(-45,765)
  a=grade(x,z);d=margin(x,z)
  if a<10 or d>223 or (d>106 and rnd.random()>.27):continue
  rad=float(min(a*.68,R(8,26)))
  if rad<7 or any(hypot(x-u,z-v)<rad+other+3 for u,v,other in cluster):continue
  cluster.append((x,z,rad))
  if len(cluster)>180:break
 for i,(x,z,rad) in enumerate(cluster):
  y=base(x,z)
  dim=max(.40,min(1.,1.26-margin(x,z)/218.))
  hue=tilt(mix(c,t,R(.18,.72)),dim)
  if winter:
   # Offset, overhanging bands of translucent-looking, fractured blue ice.
   a=R(0,tau)
   count=rnd.randint(5,8)
   block=[flat(rad*R(.74,1.04),a+tau*k/count,0.) for k in range(count)]
   tilt0=R(-.25,.25);tilt1=R(-.25,.25)
   for k,(ratio,h,colour) in enumerate([(.94,-15,col('15324a')),(1.,1.7,col('216497')),(.925,4.,col('70c6ec')),(.934,5.6,col('327baa')),(.84,9.,mix(t,sky,.16)),(.71,10.,t)]):
    pts=[(x+p.x*ratio,-z+p.y*ratio,y+h+tilt0*p.x+tilt1*p.y) for p in block]
    if k:chips.bridge(last,pts,tilt(colour,dim),True)
    last=pts
   chips.face(pts,tilt(t,dim*R(.94,1.02)))
  else:
   if key in (3,53):
    for a in range(4):
     size=rad*R(.38,.64)
     dx,dz=flat(rad*.53,1.57*a,0)[:2]
     top=R(3,14)
     chips.column((x+dx,-z+dz,y),[(-13,size),(top-4,size),(top-2,size*.83),(top,size*.81)],
       [tilt(c,.65*dim),tilt(t,.73*dim),tilt(c,1.04*dim)],6)
     if a==0 and i%2:emit.bar((x+dx-size*.52,-z+dz,y+top+.4),(x+dx+size*.49,-z+dz,y+top+.4),.59,trim,4)
   else:chips.stone(x,-z,y-7.,rad,R(11,20),hue,d=R(.58,.92),n=7,yaw=R(0,tau))
  # Light-conserving decoration around massive fortifications, leaving
  # the navigable floor completely free of trees and loose silhouettes.
  if i%3==2 or rad<10 or len(forest.f)>18000:continue
  b=B()
  if key in (2,35,43,50) and i%5 in (0,3):
   groves.pine(b,col('1d524f'),R(29,47),True)
  elif key in (1,24,51,52) and i%4==2:groves.cactus(b,malachite)
  elif key in (60,14,11,55,40,37,32) and i%5==0:groves.palm(b,mix(leaf,malachite,.68),33.)
  elif key in (19,59,41) and i%3==0:groves.ruins(b,c,t,4)
  else:groves.grow(b,draw,c,t,tilt(leaf,R(.78,1.07)),R(18,38))
  if not b.v:continue
  size=max(hypot(p[0],p[1])for p in b.v)
  if size<.1:continue
  b.c=[tilt(lit,dim) for lit in b.c]
  forest.add(b,(x,-z,y+7.4),scale=min(1.1,rad*1.39/size),a=R(0,tau))
 # Brushed retainer around the main sculpture, cut at six opposing faces.
 x0,z0=r['points'][7]
 for j in range(6):
  a=j*tau/6.
  center=(x0,-z0,9.15)
  chips.loop(center,35.3,1.35,col('31415b'),n=7,start=a,part=.154)
  chips.loop(center,33.4,.63,tilt(trim,.77),n=7,start=a,part=.116)
  if j%2==0:
   emit.loop((x0,-z0,9.57),35.5,.60,trim,n=7,start=a+.14,part=.081)
 return chips,forest,emit

def badge(model,r):
 # A raised twin retaining ring singles out a map pickup; the unique
 # original miniature is centred above it and stays readable from +Z.
 b=B()
 rad=max(hypot(x,y)for x,y,z in model.v)
 low=min(p[2]for p in model.v)
 zhigh=max(p[2]for p in model.v)
 k=min(1.56,14.8/max(1.,rad))
 dz=(zhigh-low)*k
 center=-1.3-low*k
 b.add(model,(0,0,center),scale=k)
 orange=col('ce7434');light=col('ffe9a4');blueblack=col('101931')
 b.column((0,0,-4.7),[(0,15.2),(.76,16.5),(1.74,16.4),(2.34,15.3),(2.76,14.8)],[orange,light,orange,blueblack],32)
 b.loop((0,0,-1.85),14.91,.56,orange,n=32)
 for j in range(3):
  a=tau*j/3+.57
  b.loop((0,0,-1.4),17.3,.55,light,n=11,start=a,part=.23)
  b.loop((0,0,-1.4),18.1,.37,orange,n=6,start=a-.445,part=.14)
  b.bar(flat(15.31,a,-1.4),flat(17.36,a,-1.4),.72,light,n=5)
 return b

def grain(ax,pa,r):
 climate=weather(r['key'])
 key=r['key']
 floor,edge,c,t,leaf,trim=r['colors']
 g=pa.node_tree
 b=ax.surface(pa)
 texture=b.inputs['Base Color']
 source=texture.links[0].from_socket
 pt=ax.node(g,'ShaderNodeNewGeometry',-1820,-888).outputs['Position']
 if climate in ('winter','mineral','hot'):
  factor=.021 if climate=='winter' else .018 if climate=='mineral' else .026
  n=ax.node(g,'ShaderNodeTexVoronoi',-1340,-1020)
  n.voronoi_dimensions='2D'
  n.feature='DISTANCE_TO_EDGE'
  n.inputs['Scale'].default_value=factor*(1.+.09*(key%5-2))
  n.inputs['Randomness'].default_value=.836 if climate!='mineral' else .54
  ax.wire(g,pt,n.inputs['Vector'])
  bright={'winter':'478db4','mineral':leaf,'hot':'dc5328'}[climate]
  trace=ax.hues(g,[(.0,bright),(.017,'000000'),(.048,'000000')],-1038,-1058)
  ax.wire(g,n.outputs['Distance'],trace.inputs[0])
  mid=trace.outputs[0]
  w=ax.noise(g,.031,3,.51,.18,pt,-966,-1360)
  gain=ax.hues(g,[(.294,'000000'),(.704,'bfbfbf')],-582,-1360)
  ax.wire(g,w,gain.inputs[0])
  mid=ax.mix(g,mid,gain.outputs[0],1.,'MULTIPLY',-391,-889)
  mid=ax.mix(g,source,mid,.36 if climate=='winter' else .27,'ADD',-26,-289)
 else:
  scale={'garden':(.68,1.86,1.),'badlands':(.48,2.2,1.),'estuary':(.46,1.83,1.),'valley':(1.2,.81,1.)}[climate]
  vec=ax.product(g,pt,scale,-1511,-899)
  wave=ax.noise(g,.016,3,.48,.29,vec,-1178,-948)
  seq=[]
  for i in range(9):
   pos=.3+.05*i
   seq.extend([(pos-.012,'000000'),(pos,edge if i%3 else c)])
  seq.append((.72,'000000'))
  ramp=ax.hues(g,seq,-832,-873)
  ax.wire(g,wave,ramp.inputs[0])
  mid=ax.mix(g,source,ramp.outputs[0],.106,'ADD',-144,-344)
 ax.wire(g,mid,texture)

def mechanisms(r,room):
 """Fixed, recessed field markings are distinct from live warning effects.
 Each iron has two opposing witness marks and a mechanical motion legend."""
 key=r['key'];kind=r['hazard'];rad=r['radius']
 floor,edge,c,t,leaf,trim=palette(r)
 bases,markers=B(),B()
 metal=mix(col('566a83'),edge,.33)
 line=tilt(mix(metal,col('98c8ec'),.45),.72)
 rust=tilt(mix(col('cf783e'),trim,.52),.91)
 back=col('192a42')
 rnd.seed(170690+key)
 for idx,(x,z) in enumerate(r['points'][3:5]):
  theta=-radians(r['angles'][idx])
  def rot(u,v,h):
   return (x+cos(theta)*u-sin(theta)*v,-z+sin(theta)*u+cos(theta)*v,h)
  def point(a,dist,h):return rot(dist*cos(a),dist*sin(a),h)
  def water(p,d=2):
   u,v=round(p[0]),round(-p[1])
   return 0<=u<1200 and 0<=v<720 and room[v,u]<-d
  if kind in (0,5,8,12,13,15,17):
   # Transverse teeth, directional rail or mirrored ice cleats.
   for side in (-1,1):
    strict=kind in (5,12)
    width=rad*(.40 if strict else .263)
    for j in range(-8,9):
     u=rad*j*.103
     pt=rot(u,side*width,.13)
     if not water(pt,6):continue
     bases.box(*pt,rad*.099,1.66,.28,back,theta)
     bases.box(*rot(u,side*(width+1.4),.20),rad*.096,.56,.24,line,theta)
     if j%3==0:
      bases.box(*rot(u,side*(width+3.3),.14),6.,3.2,.23,metal,theta)
      bases.box(*rot(u,side*(width+3.3),.39),4.3,1.25,.17,rust,theta)
     if kind==17:
      bases.box(*rot(u,0,.09),2.3,2.4*width,.14,mix(metal,back,.48),theta)
    for j in (-1,1):
     if strict:
      for h in range(5):
       u=j*(.41+.092*h)*rad
       v=side*width
       if not water(rot(u,v,0),6):continue
       for t0 in (-1,1):
        bases.line([rot(u+t0*2.4,v-6,.37),rot(u+t0*1.2,v-3,.35),rot(u,v+1.4,.42)],.38,line,4)
    if kind==5:
     for _ in range(8):
      u=R(-.78,.78)*rad
      v=side*(width-3)
      for j in range(4):
       prev=(u,v)
       u+=R(-7,7);v-=side*R(2.84,5.44)
       p,q=rot(*prev,.16),rot(u,v,.17)
       if water(p) and water(q):bases.bar(p,q,.32,metal,4)
  else:
   teeth=[20,18,10,12,8,12,18,14,10,3,18,12,14,18,24,18,7,8][kind]
   for j in range(teeth):
    a=tau*j/teeth
    p=point(a,rad*.84,.18)
    if not water(p,6.):continue
    for g,width,tone in [(.80,.52,metal),(.89,.36,line)]:
     da=tau/teeth
     src=[point(a+da*(k/10.-.30),rad*g,.26)for k in range(7)]
     for start,end in zip(src,src[1:]):
      if water(start)and water(end):bases.bar(start,end,width,tone,4)
    if j%2==idx:bases.bar(point(a,rad*.787,.28),point(a,rad*.9,.28),.85,rust,5)
    if kind in (2,3,7,9):
     q=point(a-.15,rad*.59,.18)
     if water(q):bases.bar(point(a,rad*.72,.18),q,.56,metal,4)
    if kind in (10,16,14):
     q=point(a,rad*.68,.38)
     if water(q):bases.bar(q,point(a,rad*.74,.38),.91,line,4)
 return bases
