# SPDX-License-Identifier: GPL-3.0-or-later
"""Small material-aware builders. All coordinates in Blender chart space X, -south, height.
A Builder is local to the hinge, axle or footing of one editable object.
"""
from math import cos,sin,sqrt,pi,tau,radians,hypot
from mathutils import Vector,Matrix
import random
rnd=random.Random()
R=rnd.uniform
one=rnd.choice
up=(0,0,1);right=(1,0,0);front=(0,-1,0)
def X(x=0,y=0,z=0):return Vector((x,y,z))
def flat(r,a,z=0):return X(r*cos(a),r*sin(a),z)
def rect(x,y,w,d):return [(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]
def tilt(c,p):return tuple(max(0.,min(252.,a*p)) for a in c)
def mix(a,b,w):return tuple(u*(1-w)+v*w for u,v in zip(a,b))
def col(t):return tuple(bytes.fromhex(t))
onyx=col('173246');ink=col('192235');slate=col('475963')
fir=col('175363');lake=col('267689');malachite=col('349578')
brass=col('b56b36');gold=col('ffb849');wheat=col('ffe5a7')
ivory=col('f5ead3');paper=col('f1d29a');steel=col('8aa2aa');silver=col('dbebeb')
red=col('df4936');amber=col('f5893d');blue=col('398db5');sky=col('6aedee')
plank=col('ba7247');bark=col('603e35');wood=col('87513d');hide=col('d6a067')
def palette(row):
 floor,edge,cliff,sand,foliage,trim=map(col,row['colors'])
 return floor,edge,cliff,sand,foliage,trim

class B:
 def __init__(self):
  self.v=[];self.f=[];self.c=[]
 def add(self,b,at=(0,0,0),scale=1,a=0,rotate=None):
  m=Matrix.Rotation(a,3,'Z')
  if rotate is not None:m=m@rotate
  if type(scale) in (float,int):scale=(scale,)*3
  m=m@Matrix.Diagonal(Vector(scale))
  n=len(self.v);p=Vector(at)
  self.v.extend(tuple(m@Vector(v)+p) for v in b.v)
  self.c.extend(b.c)
  self.f.extend([tuple(k+n for k in face) for face in b.f])
  return self
 def face(self,pts,tint):
  start=len(self.v)
  self.v.extend(map(tuple,pts));self.f.append(tuple(range(start,len(self.v))))
  if isinstance(tint[0],(list,tuple)):self.c.extend(tint)
  else:self.c.extend([tint]*len(pts))
 def bridge(self,low,high,tint,dapple=False):
  for j in range(len(low)):
   k=(j+1)%len(low)
   c=tilt(tint,1.04 if j%2 else .92) if dapple else tint
   self.face([low[j],low[k],high[k],high[j]],c)
 def column(self,p,rings,colors,n=8,angle=0,axis=up,caps=True,dapple=False):
  axis=Vector(axis).normalized()
  x=X(1) if abs(axis.z)>.999 else axis.orthogonal().normalized()
  y=axis.cross(x)
  around=[x*cos(angle+tau*i/n)+y*sin(angle+tau*i/n) for i in range(n)]
  c=Vector(p)
  if type(colors[0]) not in (list,tuple):colors=[colors]
  for i,(h,r) in enumerate(rings):
   pts=[c+axis*h+v*max(.01,r) for v in around]
   if i==0:
    if caps:self.face(pts[::-1],tilt(colors[0],.54))
   else:self.bridge(last,pts,colors[min(i-1,len(colors)-1)],dapple)
   last=pts
  if caps:self.face(last,colors[-1])
 def bar(self,p,q,r,tint,n=6,r2=None,caps=True):
  v=Vector(q)-Vector(p)
  if v.length<.01:return
  self.column(p,[(0,r),(v.length,r2 if r2 is not None else r)],tint,n,axis=v,caps=caps)
 def line(self,pts,r,tint,n=5,r2=None):
  for i,(p,q) in enumerate(zip(pts,pts[1:])):
   fade=(r-(r2 if r2 is not None else r))/(len(pts)-1)
   self.bar(p,q,r-fade*i,tint,n,r-fade*(i+1))
 def loop(self,at,rad,r,tint,axis=up,n=18,m=4,start=0,part=1):
  z=Vector(axis).normalized()
  x=X(1) if abs(z.z)>.999 else z.orthogonal().normalized();y=z.cross(x)
  p=Vector(at)
  for i in range(n+1):
   a=start+tau*part*i/n
   v=x*cos(a)+y*sin(a)
   pts=[p+v*(rad+r*cos(tau*j/m))+z*(r*sin(tau*j/m)) for j in range(m)]
   if i:self.bridge(pts,last,tint)
   last=pts
 def slab(self,points,z0,z1,tint,shade=.69):
  area=sum(x*v-y*u for (x,y),(u,v) in zip(points,points[1:]+points[:1]))
  xy=points[::-1] if area<0 else points
  low=[(x,y,z0) for x,y in xy];high=[(x,y,z1) for x,y in xy]
  self.face(low[::-1],tilt(tint,.42));self.face(high,tint)
  self.bridge(low,high,tilt(tint,shade),True)
 def box(self,x,y,z,w,d,h,c,a=0,bevel=0,shade=.76):
  def shape(b,z):
   return [(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z) for u,v in rect(0,0,w-b,d-b)]
  low=shape(0,z);high=shape(0,z+h-bevel)
  self.face(low[::-1],tilt(c,.46));self.bridge(low,high,tilt(c,shade),True)
  if bevel:
   pts=shape(min(bevel*1.8,w*.54,d*.54),z+h)
   self.bridge(high,pts,tilt(c,1.08));high=pts
  self.face(high,c)
 def stone(self,x,y,z,r,h,c,d=.85,n=6,yaw=0,noise=.21):
  j=r*noise
  fac=[(cos(yaw+tau*k/n)*R(r-j,r+j),d*sin(yaw+tau*k/n)*R(r-j,r+j)) for k in range(n)]
  for k,(size,t) in enumerate([(.85,-.4),(1.,.23),(.66,.81)]):
   pts=[(x+u*size,y+v*size,z+h*(t+R(-noise,noise))) for u,v in fac]
   if k:self.bridge(last,pts,tilt(c,.56 if k==1 else .86),True)
   else:self.face(pts[::-1],tilt(c,.42))
   last=pts
  for k in range(n):
   self.face([pts[k],pts[(k+1)%n],(x+j*.7,y-j*.6,z+h)],tilt(c,R(.93,1.1)))
 def shard(self,base,r,h,c,dx=0,dy=0,n=5,gloss=.53):
  x,y,z=base;a=R(0,tau)
  p=Vector(base);high=p+X(dx,dy,h)
  foot=[p+flat(r*R(.72,1.16),a+tau*j/n) for j in range(n)]
  rim=[p+(v-p)*R(.53,.84)+X(dx*.71,dy*.71,h*R(.56,.84)) for v in foot]
  for i in range(n):
   j=(i+1)%n;t=tilt(c,R(.58,1.12))
   self.face([foot[i],foot[j],rim[j],rim[i]],[tilt(t,.5),tilt(t,.56),tilt(t,1.12),t])
   self.face([rim[i],rim[j],high],mix(t,silver,gloss*R(.51,1.07)))
  self.face(foot[::-1],tilt(c,.42))
 def flag(self,x,y,z,c=red,h=30,b=12,s=1):
  self.bar((x,y,z),(x,y,z+h+1),.82,bark)
  self.column((x,y,z+h),[(0,1.5),(1.9,1.5),(3.1,.5)],gold,6)
  for j in range(5):
   def wave(j,k):
    t=j/5
    return (x+t*b*s,y+sin(t*5)*1.89,z+h-1-1.2*t+sin(t*5)*.7-k*(.27*h if j!=5 else .13*h))
   self.face([wave(j,1),wave(j+1,1),wave(j+1,0),wave(j,0)],c if j<4 else gold)
 def lamp(self,x,y,z,s=1.,hue=gold):
  self.column((x,y,z),[(k*s,r*s) for k,r in [(0,2),(5,1.8),(5.7,3.5),(7,3.5),(13,3.1),(14,4.),(18,.6)]],[onyx,brass,gold,hue,brass,fir],6)
  for i in range(3):
   v=flat(s*3,tau*i/3)
   self.bar(v+X(x,y,z+s*6),v+X(x,y,z+s*14),s*.45,onyx,4)
 def spoke(self,c,rad,n=8,style=0,axis=front):
  # Riveted wheel. Insert webbing or paddles for wind and water power.
  w=B()
  w.loop((0,0,0),rad,rad*.086,plank if style!=2 else gold,n=n*2)
  w.column((0,0,0),[(-rad*.19,rad*.22),(rad*.09,rad*.22),(rad*.13,rad*.2),(rad*.22,rad*.12)],[onyx,brass,gold],8)
  for i in range(n):
   a=tau*i/n
   w.bar((0,0,0),flat(rad*(1.23 if style==0 else 1),a),rad*.056,brass,5)
   if style==1:w.box(cos(a)*rad,sin(a)*rad,-.27*rad,rad*.25,rad*.15,rad*.54,hide,a)
   if style==2:w.face([flat(rad*.36,a),flat(rad,a),flat(rad,a+tau*.69/n),flat(rad*.54,a+tau*.53/n)],paper if i%2 else red)
  self.add(w,c,rotate=Vector(up).rotation_difference(Vector(axis)).to_matrix())
