# SPDX-License-Identifier: GPL-3.0-or-later
"""Caster-side Cycles studies at 43 native ticks, including the actual core
and the native six-neighbour troop positions. Same camera as a fresh practice
match. No runtime image, retouching, HUD or screenshot enters this scene."""
import json,bpy
from mathutils import Quaternion
from math import sin,cos,tau,pi,sqrt
from roster import SCENES,GFX

def cast(ax,s,cells,kind):
 event_id=23 if kind==7 else kind
 event=next(s[i:i+10]for i in range(832,s[60],10)if s[i+2]==2 and s[i+3]==0 and s[i+6]==event_id and s[i+7]==-1)
 t=(s[0]-event[1])*.001
 assert s[2]==2 and s[104]==1000 and t==.301
 old=set(cells.objects)
 def mat(label,rgb,e=1.,alpha=1.):
  m=ax.mat(label,rgb,.19,.36,.29,e=e)
  if alpha<1.:ax.translucent(m,alpha)
  m.cycles.emission_sampling='NONE'
  return m
 def pop(x):return 1-(1.-min(1.,max(0.,x)))**3
 def ray(a,r=1,z=0):return ax.V((r*cos(a),-r*sin(a),z))
 def rnd(n):return (sin(n*26.6931+12.721)*739.21397)%1.
 def lift(z):return ax.Z*z
 p=ax.V((s[105],-s[106],12.))
 scale=.74
 colour={20:'43caff',21:'3cf6cf',22:'aa67ff',7:'fe4c1d'}[kind]
 white=mat("Peak · pin light",'edfeff',6.7)
 spark=mat("Trailing sparks",colour,4.53)
 main=mat("Conductor",colour,2.28,.87)
 haze=mat("Veil",colour,.99,.119)
 glass=mat("Reflections",colour,1.73,.33)
 hot=mat("Bright rim",'99e7ff' if kind==20 else 'fff8a2' if kind!=22 else 'aad7ff',3.56,.9)
 def shock(radius):
  center=p-lift(1.4)
  ax.ring(center,radius*.82,haze,radius*.087,99)
  ax.ring(center,radius*.805,glass,.44,97)
  for j in range(3):
   ring=[center+ray(i*tau/187,radius*(.816+.137*(rnd(i*5+j)-.5)),j*.46)for i in range(187)]
   ax.path(ring,hot if j==0 else main,.406,True,name="Travelling shock",sides=1)
 def glint(point,r,m=white):
  ax.star(point,r,m,pi*.084,h=.14,inner=.166)
  ax.disc(point-lift(.25),r*.67,.08,glass,n=12)
 def vapor(a,r,n):
  for j in range(n):
   key=rnd(kind+j*31)
   b=a+(j+.35*key)*tau/n
   pos=p+ray(b,r*(.47+.541*rnd(kind+j*77)),3.71+key*17.)
   glint(pos,1.+1.73*key,hot if j%5 else white)
 def strand(a,b,curve,width,material=hot):
  pts=[];weight=[]
  for i in range(21):
   u=i/20.;bump=sin(u*pi)
   pts.append(a.lerp(b,u)+curve*bump)
   weight.append(.163+.91*bump)
  ax.path(pts,material,width,name="Particle trail",w=weight,sides=1)
  ax.path([q-lift(.17)for q in pts],glass,width*3.3,name="Trail edge",w=weight,sides=1)
 def plate(size):
  for radius in (.18,.35,.47,.69,.97):
   ax.disc(p-lift(2.-.46*radius),size*radius,.062,haze,n=62)
  glint(p+lift(5.),size*.41)
  ax.star(p+lift(.14),.79*size,hot,.138,h=.071,n=4,inner=.047)
 if kind==20:
  u=t/1.41;a=.36*pop(u)
  r=min(86.*scale,162*.354)*pop(1.82*t)
  shock(min(86.*scale,162*.354)*1.56*pop((t-.041)/1.23))
  plate(r*.95)
  for radius in [.554,.623]:
   ax.path([p+ray(a+j*tau/6,r*radius,1.) for j in range(6)],glass,.72,True)
  for j in range(6):
   u=a+j*tau/6
   x=ray(u,r);y=ray(u+tau/4,r)
   q=p+lift(1.76)
   ax.bar(q,q+x*.917,1.66,main,top=.71)
   ax.bar(q+lift(.8),q+x*.921+lift(.8),.56,white,top=.347)
   for k in (-1,1):
    for h in [.45,.664]:ax.bar(q+x*h,q+x*(h+.16)+y*k*.18,.88,hot,top=.59)
   foot=q+ray(u,29.*pop(t*2.63))
   head=foot+ray(u,scale*20.5,scale*24.)
   mid=foot.lerp(head,.54)
   verts=[foot,mid+ray(u+pi*.5,4.31),mid+lift(5.),mid+ray(u-pi*.5,4.31),mid-lift(4.2),head]
   faces=[(i,e,f) for i in (0,5) for e,f in ((1,2),(2,3),(3,4),(4,1))]
   ax.mesh("Frozen needle",verts,faces,[glass,main,spark,white],False,[0,1,2,1,2,3,2,1])
   glint(head+lift(2.),5.71)
  vapor(a,r*1.19,19)
 elif kind==21:
  u=t/1.73
  reach=min(89.*scale,162*.361)
  radius=reach*pop(t*1.661)
  shock(reach*1.83*pop(t*1.28))
  plate(reach*.71)
  for i in range(2):
   base=1.1*u if not i else -.43*u-.33
   pts=[]
   for h in range(8*42):
    a=base+tau*h/(42*8)
    f=abs(((h/42+.5)%1)-.5)
    r=(.861-.29*f-.39*f*f if not i else .53-.264*f-.42*f*f)*radius
    pts.append(p+ray(a,r,1.+i))
   ax.path(pts,glass,2.962,True)
   ax.path([p+lift(.71)for p in pts],hot if not i else spark,.831,True)
  ax.ring(p,radius*.904,main,.411)
  for j in range(8):
   a=j*pi*.25+pop(u)*.97
   root=p+ray(a,11.,1.)
   tip=p+ray(a,reach*.731*pop(u*1.81),6.)
   for k in [-1,1]:
    strand(root+ray(a+pi*.5,7.*k),tip,ray(a+pi*.5,1.38*k,8.),.61 if k==1 else .372,spark if k==1 else hot)
   glint(tip,4.7)
  vapor(1.,64.,28)
 elif kind==22:
  u=t/1.13
  r=73.*scale*pop(u*1.83)
  plate(r*1.05)
  for j in range(3):
   a=tau*j/3-u*2
   pts=[p+ray(a-3.*q/70.,r*(.15+q*.01),2+q/70.)for q in range(71)]
   ax.path(pts,glass,2.86,name='Outer eddy')
   ax.path(pts,main,.891,name='Inner eddy')
  ax.ring(p,r*.578,hot,.337,71)
  ax.ring(p,r*.84,main,.61,77)
  for i in range(12):glint(p+ray((i/12+u*1.42)*tau,r*.83,4.),1.35)
  strand(p+lift(2.),ax.V((600,-360,13)),lift(19.),.76,main)
  vapor(.51,47.,16)
 else:
  u=t/1.28
  r=min(107.*scale,162*.44)*pop(t*1.49)
  plate(r*.86)
  shock(min(128.,162*.65)*pop(t*1.21))
  for i in range(2):
   pts=[]
   for j in range(192):
    a=tau*j/192
    radial=.73+.078*(rnd(j)-.5)+.067*cos(9.*a+2.7-2.*u)+.027*sin(17.*a-4*u)
    pts.append(p+ray(a,r*radial*(.61 if i else 1),3.-i))
   ax.path(pts,glass,3.7,True)
   ax.path(pts,main,1.74,True)
   ax.path([q+lift(1.)for q in pts],hot if not i else spark,.65,True)
  for j in range(13):
   a=j*2.34+event[0]*.53+u*1.21
   begin=p+ray(a,15.,1.)
   tip=begin+ray(a,32.,15.)
   strand(begin,tip,lift(8.),1.36,main)
   glint(tip,2.731,spark)
  vapor(.21,r,19)
 # Restore the exact handcrafted model, pivot and camera-space angular pose.
 with bpy.data.libraries.load(str(SCENES/'经典道具_23.blend'),link=False) as (catalog,copies):
  copies.objects=[f'Drop{kind:02d}']
 model=copies.objects[0]
 cells.objects.link(model)
 theta,phi,rho,dx,dy,dz,width=json.loads((GFX/'poses.gd').read_text().split('BOOK:=')[1])[kind]
 angle=theta*tau/360;yaw=phi*tau/360
 direction=ax.V((sin(yaw)*cos(angle),-cos(yaw)*cos(angle),sin(angle)))
 orient=(-direction).to_track_quat('-Z','Y')@Quaternion(ax.Z,rho*tau/360.)
 u=t/1.24
 swing=Quaternion(ax.Y,.66*(1.-u)**3-.22*u)@Quaternion(ax.X0,-.11*sin(pi*u))@Quaternion(ax.Z,.07*sin(u*tau))
 model.rotation_mode='QUATERNION'
 model.rotation_quaternion=swing@orient.inverted()
 w=scale*38.*(1.+.127*sin(pi*pop(u*4)))*pop(4*u)/width
 model.scale=(w,)*3
 model.location=p+lift(29.)+ax.Y*((10+14*u)*scale)-model.rotation_quaternion@ax.V((dx,-dz,dy))*w
 for m in model.data.materials:m.cycles.emission_sampling='NONE'
 extras=list(set(cells.objects)-old)
 for obj in extras:obj.visible_shadow=False
 return extras
