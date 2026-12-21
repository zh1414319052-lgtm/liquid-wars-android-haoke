# SPDX-License-Identifier: GPL-3.0-or-later
"""Pocket relics. Everything from gimbals to cut stones is a solid,
including the small details. Front +Z, top +Y; one mobile surface per relic."""
import bpy,numpy as np,math,random
from math import cos,sin,pi,tau,sqrt,radians,atan2
from mathutils import Vector as V, Matrix, Quaternion, Euler
from contextlib import contextmanager
from functools import lru_cache

# (name, metal, roughness, emission, coat)
finishes=[
 ('Polished gold',.834,.177,.123,.27),
 ('Kiln enamel',.2,.248,.072,.27),
 ('Eldritch light',.23,.217,.614,.22),
 ('Cut crystal',.405,.143,.094,.65),
 ('Hammered pewter',.68,.34,.02,.18),
 ('Silk',.125,.47,.01,.09),
 ('Obsidian',.48,.185,.005,.65),
 ('Absolute shadow',0.,1.,.0,0.),
 ('Nacre',.26,.285,.098,.52),
 ('Incandescent',.15,.22,1.92,.3)]
def M(c,k=0):return k,c
def E(c):return M(c,1)
def G(c):return M(c,2)
def C(c):return M(c,3)
def H(c):return M(c,4)
def T(c):return M(c,5)
def O(c):return M(c,6)
def L(c):return M(c,9)
gold=M('ffb936');light=M('ffdf78');brass=M('b56828');copper=M('dd6831')
white=M('fff6d5');silver=M('c6e7ff');blueSteel=M('4d79a3')
bronze=M('7f361d');dusk=H('422233');onyx=O('101832');rim=H('31436d')
pearl=M('fbefe1',8);lake=E('063f68');ink=E('08112e');black=M('03020a',7)
sea=E('08a588');snow=G('edffff');ember=G('ff5818')
arctic=[C(c)for c in '1364fd 57aeff 14cefc 55efff aef8ff 428bff f5ffff 30d4fc'.split()]
deeps=[C(c)for c in '061b5c 0665e9 3031ae 1f48cf 078ffd 485bff 1bb9ff 167bff'.split()]
jade=[C(c)for c in '006961 008c7d 04fba6 30ffdc 009562 047c93 78ffe7 1fd786'.split()]
ruby=[C(c)for c in 'ae092c ff1a13 e0091b ff550c ff9f4d f8181c ff2e55 ce0616'.split()]
pink=[C(c)for c in '9d0058 e4087d fe1a6f ff5785 ff98bf ed0871 fd408f e3249b'.split()]
violet=[C(c)for c in '3b19af 6328fb 8753ff 956bff d67fff 4042ff f8adff 6829ff'.split()]
sun=[C(c)for c in 'f88218 ffcc2c ffb527 ffec71 fff79a ffb435 fffbc4 ffbb36'.split()]
@lru_cache(None)
def linear(kc):
 k,c=kc
 v=bytes.fromhex(c)
 return tuple(((x/255.+.055)/1.055)**2.4 if x>10 else x/3294.6 for x in v)+(1.,)
def materials():
 mats=[]
 for idx,(name,met,rough,em,coat) in enumerate(finishes):
  mat=bpy.data.materials.new(name)
  if mat.node_tree is None:mat.use_nodes=True
  bs=mat.node_tree.nodes.get('Principled BSDF')
  tint=mat.node_tree.nodes.new('ShaderNodeVertexColor')
  tint.layer_name='Champleve';tint.location=(-466,240)
  mat.node_tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
  mat.node_tree.links.new(tint.outputs[0],bs.inputs['Emission Color'])
  for slot,value in (('Metallic',met),('Roughness',rough),('Emission Strength',em),('Coat Weight',coat),
                     ('Coat Roughness',.13),('Specular IOR Level',.0 if idx==7 else .425)):
   bs.inputs[slot].default_value=value
  if idx==5:
   bs.inputs['Sheen Weight'].default_value=.17
  mats.append(mat)
 return mats
def tr(p=(0,0,0),a=0,scale=1,x=0,y=0):
 s=[scale]*3 if isinstance(scale,(float,int)) else scale
 return Matrix.Translation(V(p))@Euler((radians(x),radians(y),radians(a))).to_matrix().to_4x4()@Matrix.Diagonal((*s,1.))
def unit(a):return V((cos(a),sin(a),0.))
Z=V((0,0,1));Y=V((0,1,0));X=V((1,0,0))
def polar(r,deg=0,z=0):return unit(radians(deg))*r+Z*z
def lerp(a,b,t):return a*(1-t)+b*t
def smooth(pts,n=4):
 pts=[np.array(p,dtype='f')for p in pts]
 arr=[pts[0],*pts,pts[-1]];res=[]
 for a,b,c,d in zip(arr,arr[1:],arr[2:],arr[3:]):
  for j in range(n):
   t=j/n
   res.append(tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)))
 return res+[tuple(pts[-1])]
def loop(pts,n=3):
 return smooth([pts[-1],*pts,pts[0],pts[1]],n)[n:-n-1]
def area(p):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(p,p[1:]+p[:1]))
def rounded(w,h,r,n=4):
 return [(x+r*cos((k+j/n)*pi/2),y+r*sin((k+j/n)*pi/2)) for k,(x,y) in enumerate(((w/2-r,h/2-r),(-w/2+r,h/2-r),(-w/2+r,-h/2+r),(w/2-r,-h/2+r))) for j in range(n+1)]
def regular(n,r,a=0):return [polar(r,a+i*360/n)[:2]for i in range(n)]
def star(r,inner=.41,n=4,a=0):return [polar(r*(1. if j%2==0 else inner),a+j*180/n)[:2]for j in range(n*2)]
def inset(p,d):
 out=[]
 for a,b,c in zip(p[-1:]+p[:-1],p,p[1:]+p[:1]):
  prev=(V(b)-V(a)).normalized();nex=(V(c)-V(b)).normalized()
  v=(prev+nex).normalized()
  edge=min(2.6*d,d/max(.16,prev.dot(v)))
  out.append(V(b)+V((-v[1],v[0]))*edge)
 return out
def choose(mat,i):return mat[i%len(mat)] if isinstance(mat,list) else mat

class Bench:
 def __init__(self,ratio=1.):
  self.pos=[];self.faces=[];self.tints=[];self.polish=[]
  self.matrix=Matrix.Identity(4);self.flip=False;self.ratio=ratio
 @contextmanager
 def at(self,*a,**k):
  with self.delta(tr(*a,**k)):
   yield
 @contextmanager
 def delta(self,m):
  old=self.matrix;flip=self.flip
  self.matrix=old@m;self.flip=self.matrix.determinant()<0
  yield
  self.matrix=old;self.flip=flip
 def points(self,pts):
  start=len(self.pos)
  self.pos.extend(tuple(self.matrix@V(p))for p in pts)
  return list(range(start,len(self.pos)))
 def face(self,ids,m,polish=False):
  self.faces.append(tuple(reversed(ids))if self.flip else tuple(ids))
  self.tints.append(m)
  self.polish.append(polish)
 def stitch(self,a,b,m,soft=False):
  n=len(a);assert n==len(b)
  for i in range(n):
   j=(i+1)%n
   self.face((a[i],a[j],b[j],b[i]),choose(m,i),soft)
 def turns(self,n):return max(5,int(n*self.ratio+.5))
 def spin(self,p,profile,m,n=36,axis=Z,a=0,polish=True,end=True,oval=1.):
  if polish:n=self.turns(n)
  rot=Z.rotation_difference(V(axis).normalized())
  vectors=[rot@V((cos(tau*k/n+radians(a)),oval*sin(tau*k/n+radians(a)),0))for k in range(n)]
  org=V(p);axis=V(axis).normalized()
  last=None
  for j,(z,r) in enumerate(profile):
   pts=self.points([org+axis*z+v*r for v in vectors])
   if last:self.stitch(last,pts,choose(m,j-1),polish)
   elif end:self.face(pts[::-1],choose(m,0))
   last=pts
  if end:self.face(pts,choose(m,len(profile)-2))
 def disk(self,p,r,h,m,b=.18,n=36,**kw):
  b=min(b,h*.49,r*.3)
  self.spin(p,[(-h*.5,r-b),(-h*.5+b,r),(h*.5-b,r),(h*.5,r-b)],m,n,**kw)
 def pearl(self,p,r,m=pearl,n=14,k=9,s=1.,axis=Z):
  k=max(4,self.turns(k))
  self.spin(p,[(r*s*sin(t),max(r*.015,r*cos(t)))for t in ((.99*j/k-.495)*pi for j in range(k+1))],m,n,axis=axis)
 def ring(self,p,r,d,m=gold,n=48,k=8,axis=Z,oval=1.):
  k=max(5,self.turns(k));n=self.turns(n)
  q=Z.rotation_difference(V(axis).normalized())
  pts=[unit(tau*i/k)for i in range(k)]
  start=prev=None;org=V(p)
  for i in range(n):
   a=tau*i/n;u=unit(a)
   o=org+q@V((u.x*r,u.y*r*oval,0))
   s=self.points([o+q@(u*(v.x*d)+Z*(v.y*d)) for v in pts])
   if prev:self.stitch(s,prev,choose(m,i-1),True)
   else:start=s
   prev=s
  self.stitch(start,prev,choose(m,n-1),True)
 def bar(self,a,b,r,m=gold,n=10,r2=None,polish=True):
  d=V(b)-V(a)
  self.spin(a,[(0.,r),(d.length,r if r2 is None else r2)],m,n,axis=d,polish=polish)
 def tube(self,path,r,m=gold,n=8,sub=1,closed=False,polish=True,flat=1.):
  if sub>1:path=(loop if closed else smooth)(path,max(2,round(sub*self.ratio)))
  sizes=[max(.004,float(t[3])) if len(t)>3 else r for t in path]
  pts=[V(t[:3]) for t in path]
  n=self.turns(n) if polish else n
  v=None;ids=None;last=None;fix=None
  for i,(pt,d) in enumerate(zip(pts,sizes)):
   df=(pts[(i+1)%len(pts)] if closed or i+1<len(pts)else pt)-(pts[i-1]if i or closed else pt)
   df.normalize()
   if not v:
    v=df.cross(Z if abs(df.z)<.92 else Y).normalized()
   else:
    v=(v-df*v.dot(df)).normalized()
   w=df.cross(v).normalized()
   a=self.points([pt+d*(v*cos(tau*j/n)+w*flat*sin(tau*j/n)) for j in range(n)])
   if i==0:
    if not closed:self.face(a[::-1],choose(m,0))
    fix=a
   else:self.stitch(last,a,choose(m,i-1),polish)
   last=a
  if closed:self.stitch(last,fix,choose(m,len(pts)-1),polish)
  else:self.face(last,choose(m,len(pts)-2))
 def plate(self,pts,z,h,m,b=.12,soft=False):
  pts=list(pts)
  if area(pts)<0:pts.reverse()
  b=min(b,h*.49)
  sm=inset(pts,b)
  last=None
  for i,(coords,off) in enumerate([(sm,-h/2),(pts,-h/2+b),(pts,h/2-b),(sm,h/2)]if b>0 else [(pts,-h/2),(pts,h/2)]):
   row=self.points([(x,y,z+off)for x,y in coords])
   if last:self.stitch(last,row,choose(m,i-1),soft)
   else:self.face(row[::-1],choose(m,0))
   last=row
  self.face(last,choose(m,3))
 def box(self,p,w,h,d,m,r=.45,b=.14):
  with self.at(p):
   self.plate(rounded(w,h,min(r,w*.48,h*.48)),0,d,m,b,True)
 def cut(self,p,r,mats,n=10,h=1.,a=0,oval=1.):
  # Portuguese-style alternating pavilion / kite cut. Offset facet rows;
  # highlights are part of the stone, even when viewed at subpixel scales.
  with self.at(p,a,(r,r*oval,r*h)):
   last=None
   for j,(z,r0,angle)in enumerate([(-.72,.035,0),(-.16,.986,.0),(-.035,1.,0.),(.215,.82,.5),(.415,.495,.0)]):
    row=self.points([unit((i+angle)*tau/n)*r0+Z*z for i in range(n)])
    if not last:self.face(row[::-1],mats[0])
    elif j==2:self.stitch(last,row,mats[1])
    else:
     for i in range(n):
      l=last[i];prev=last[i-1];c=row[i];pr=row[i-1]
      q=i*3+(j*3 if j<4 else 4)+(2 if i>n//2 else 0)
      diag=(prev,l,pr),(l,c,pr)
      if j==4:diag=(prev,l,c),(prev,c,pr)
      for k,t in enumerate(diag):
       self.face(t,mats[(q+k*5)%len(mats)])
    last=row
   center=self.points([(0.,0.,.48)])[0]
   for j in range(n):self.face((last[j-1],last[j],center),mats[(3+j%3)%len(mats)])
 def set(self,p,r,mats,metal=gold,n=10,frame=.16):
  self.disk(p,r*(1+frame),r*.56,[brass,metal,light],r*.11,max(12,n*2))
  self.ring(V(p)+Z*r*.24,r*(1.+frame*.21),r*.087,metal,n=max(16,n*2),k=6)
  self.cut(V(p)+Z*r*.3,r,mats,n)
 def blade(self,path,m,sub=1,sharp=1.,outline=None):
  """Ribbon of asymmetrical cross sections (x,y,z,half width,relief).
     Coordinates follow the spine; the apex is always on the viewer side."""
  if sub>1:path=smooth(path,max(2,int(sub*self.ratio+.5)))
  path=[tuple(p)for p in path];strips=[];rails=[[],[]]
  for i,(x,y,z,w,h) in enumerate(path):
   tang=V(path[min(i+1,len(path)-1)][:3])-V(path[max(0,i-1)][:3])
   right=tang.cross(Z).normalized();p=V((x,y,z))
   w=max(.025,w);h=max(.03,h)
   dirs=[(-1,0),(-.64,-.57),(0,-.71),(.64,-.57),(1,0),(.79,.48),(0,sharp),(-.72,.47)]
   row=self.points([p+right*(w*f)+Z*(h*d)for f,d in dirs])
   if strips:self.stitch(row,strips[-1],m,sub>1)
   else:self.face(row,choose(m,0))
   rails[0].append(p+right*w);rails[1].append(p-right*w)
   strips.append(row)
  self.face(strips[-1][::-1],choose(m,0))
  if outline:
   for rail in rails:self.tube(rail,*outline)
 def contact(self,me):
  # A short hemispherical survey on the final solids darkens recesses in
  # the keyhole, between chain links, under prongs and inside fabric folds.
  from mathutils.bvhtree import BVHTree
  tree=BVHTree.FromPolygons(self.pos,self.faces)
  rays=[unit(i*2.39996322973)*sqrt(1-((i+.5)/24.)**2)+Z*((i+.5)/24.) for i in range(24)]
  def measure(v):
   q=Z.rotation_difference(v.normal)
   origin=v.co+.037*v.normal
   total=0.
   for ray in rays:
    _,_,_,dist=tree.ray_cast(origin,q@ray,4.3)
    if dist!=None:total+=(1.-dist/4.3)*(.55+ray.z*.9)
   return min(1.,total/len(rays))
  return np.array([measure(v) for v in me.vertices],np.float32)
 def object(self,collection,name,mats,at,ambient=True):
  me=bpy.data.meshes.new(name)
  me.from_pydata(self.pos,[],self.faces)
  for mat in mats:me.materials.append(mat)
  me.polygons.foreach_set('material_index',np.array([m[0]for m in self.tints],dtype=np.int32))
  me.polygons.foreach_set('use_smooth',np.array(self.polish,dtype=bool))
  me.update()
  assert not me.validate(verbose=False),name
  ids=np.repeat(np.arange(len(self.faces)),[len(p)for p in self.faces])
  col=me.color_attributes.new('Champleve','FLOAT_COLOR','CORNER')
  data=np.asarray([linear(c)for c in self.tints],np.float32)[ids]
  col.data.foreach_set('color',data.ravel())
  me.color_attributes.active_color=col
  # One Godot surface. UV0.x selects a material, UV0.y is occlusion.
  uv=me.uv_layers.new(name='Lustre')
  vals=np.array([((k+.5)*.1,1.)for k,_ in self.tints],np.float32)[ids]
  if ambient:
   occ=self.contact(me)
   vals[:,1]=1.-occ[np.array([i for f in self.faces for i in f])]
  uv.data.foreach_set('uv',vals.ravel())
  ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
  ob.location=at
  return ob
