# SPDX-License-Identifier: GPL-3.0-or-later
"""The all-team freeze at +434 ms, in the same plane as the game.
Use actual USE events, origins and radii. Reconstruct the leading shock,
the six-armed caster seal, ice facets, streamers and their marquetry centre.
These offline meshes have no place in a play build."""
from math import sin,cos,tau,sqrt
def salvo(ax,s,cells):
 from powers import Bench,snowflake,materials
 old=set(cells.objects)
 def light(name,rgb,e,alpha=1.):
  m=ax.mat(name,rgb,.21,.32,.28,e=e)
  m.cycles.emission_sampling='NONE'
  if alpha<1.:ax.translucent(m,alpha)
  return m
 rim=light('Shock boundary','39beff',1.33,.74)
 line=light('Snow filigree','97efff',2.72,.86)
 core=light('White core','c1fcff',4.1)
 mist=light('Icy ether','40adfd',.74,.084)
 fog=light('Soft edge','307eff',.63,.045)
 dark=light('Glass body','1372bc',.55,.95)
 blue=light('Hex ring','2089ff',1.8,.64)
 def pos(x,y,z=10):return ax.V((x,-y,z))
 def ray(a,length):return pos(cos(a)*length,sin(a)*length,0)
 def pop(x):return 1.-(1.-min(1.,max(0.,x)))**3
 def rnd(n):return (sin(n*26.6931+12.721)*739.21397)%1.
 def crystal(p,a,w,n):
  mid=p+ray(a,n*.48)+ax.Z*n*.66
  dim=p+ray(a,n)+ax.Z*n
  n1=ray(a+1.5708,w)
  e1=ray(a,w*.56)+ax.Z*.37*w
  v=[p,mid+n1,mid+e1,mid-n1,mid-e1,dim]
  f=[(i,j,k) for i in (0,5) for j,k in [(1,2),(2,3),(3,4),(4,1)]]
  ax.mesh("Splinter",v,f,[dark,rim,core,line],False,[0,1,0,3,1,3,2,0])
 def pulse(p,r):
  ax.disc(p,r,.18,fog,n=54)
  ax.disc(p+ax.Z*.23,r*.76,.16,mist,n=52)
  ax.ring(p+ax.Z*.49,r*.86,blue,1.54,59)
  ax.ring(p+ax.Z*.72,r*.82,line,.71,65)
  ax.ring(p+ax.Z*.87,r*.85,mist,6.45,65)
  for i in range(3):
   path=[p+ray(a*tau/72,r*(.83+.13*(rnd(a+i*17)-.5)))+ax.Z*(2.+i*.8) for a in range(72)]
   ax.path(path,line if i==1 else blue,.61,True,name='Ice slick',sides=1)
 def flake(p,r,a):
  pulse(p,r)
  for radius in (.54,.62):
   ax.path([p+ray(a+j*tau/6,r*radius)+ax.Z for j in range(6)],rim,1.21,True)
  for j in range(6):
   u=a+j*tau/6
   x=ray(u,r);y=ray(u+tau/4,r)
   q=p+ax.Z*1.77
   ax.bar(q,q+x*.91,2.44,rim,top=1.41)
   ax.bar(q+ax.Z,q+x*.9+ax.Z,.88,core,top=.68)
   for k in (-1,1):
    for t in [.47,.641]:ax.bar(q+x*t,q+x*(t+.14)+y*k*.162,1.91,line,top=.74)
   crystal(q+ray(u,28.),u,4.67,30.)
  b=Bench(.65)
  snowflake(b)
  medal=b.object(cells,"Freeze",materials(),p+ax.Z*34.+ax.Y*21.,False)
  medal.scale=(1.46,)*3
  medal.rotation_euler[2]=-.11
 trans=[s[i:i+10] for i in range(832,s[60],10) if s[i+2]==2 and s[i+6]==20]
 spell=next(e for e in trans if e[9]==2)
 t=(s[0]-spell[1])*.001
 p=pos(*s[82:84],11)
 r=86.*1.59*pop(t*1.82)
 flake(p,r,.36*pop(t/1.41))
 for j in range(12):
  a=tau*(j+rnd(j*9)*.36)/12
  point=p+ray(a,r*.91)+ax.Z*4.
  ax.path([p+ax.Z*2.,p+ray(a+.11,r*.61)+ax.Z*7.,point],line,.51)
  crystal(p+ray(a,r*.22),a+.37,2.2,r*.46)
  for h in range(3):
   z=point+ray(a+2.36*h,r*.23*rnd(h+j*11))
   ax.bar(z+ax.Z*4.,z+ax.Z*8.,1.69,core,n=6)
 for e in trans:
  if e[9]!=6:continue
  j=e[7];seed=e[0]
  z=pos(e[4],e[5],10.)
  age=t-.082-.061*(j%5)
  if age<=0:continue
  radius=max(17.,min(51.,13.+sqrt(s[104+80*j])*.413))
  pulse(z,max(8.,1.51*radius*pop(age*2.2)))
  for q in range(14):
   a=(q+seed)*2.3999
   ax.bar(z,z+ray(a,radius*(.42+rnd(seed+q)*.71))+ax.Z*2.,1.09,line,top=.23,n=6)
  ax.bar(p+ax.Z*4,z+ax.Z*3.,1.73,fog,n=7)
  ax.bar(p+ax.Z*6,z+ax.Z*5.,.67,rim,n=7)
  for i in range(7):
   k=rnd(seed+i*2);m=rnd(seed+i*2+1)
   f=pop((age-.146*m)*3.29)
   if f<.01:continue
   a=i*tau/7+.16*m+seed*.263
   q=z+ray(a,radius*(.79+.34*m))
   crystal(q,a,(1.33+2.24*k)*f,(10.+k*21.)*f)
   crystal(q+ray(a+1.57,3.),a+.44,(.86+m)*f,(8.+k*11.)*f)
  for a in range(6):
   u=(a+.44*rnd(seed+13*a))*tau/6+seed*.241
   ax.bar(z,z+ray(u,radius*(.8+.83*rnd(seed+13*a))),1.56,mist,top=.53,n=5)
 extras=list(set(cells.objects)-old)
 for ob in extras:ob.visible_shadow=False
 return extras
def inventory(ax,s,cells,row):
 """Add all live neutral pickups, the two map tools and the idle beacons."""
 import bpy,json
 from roster import SCENES,GFX
 from mathutils import Quaternion
 old=set(cells.objects)
 frames=json.loads((GFX/'poses.gd').read_text().split('BOOK:=')[1])
 wants=[(i,s[696+i*10:706+i*10]) for i in range(6)]
 kinds=set(7 if b[0]==23 else b[0]for i,b in wants if b[0]>=0 and b[3]>0)
 stage=bpy.context.scene
 with bpy.data.libraries.load(str(SCENES/'经典道具_23.blend'),link=False) as (catalog,copies):
  copies.objects=[f'Drop{i:02d}'for i in sorted(kinds)]
 kit=dict(zip(sorted(kinds),copies.objects))
 glow=ax.mat('Pickup beacon','ffd583',.32,.45,.35,e=1.19)
 glow.cycles.emission_sampling='NONE'
 low=ax.mat('Dormant traps','2385c2',.39,.28,e=.43)
 low.cycles.emission_sampling='NONE'
 ax.translucent(low,.56)
 for j in range(2):
  k=634+10*j
  item=stage.objects['Charm%d'%j]
  item.hide_render=not s[k+2] or s[k+3]<1
  if not item.hide_render:
   hp=s[k+3]/1200.
   item.scale*=1.17*(.71+.29*sqrt(hp))
   item.location.z=19.
   ax.ring(ax.V((*item.location.xy,6.4)),33.,glow,.82,54)
  k=664+14*j
  for a in range(4):
   t=a*1.57079633
   ax.ring(ax.V((s[k],-s[k+1],1.14)),row['radius']*.94,low,1.01,19,start=t+.1,end=t+1.44)
 for i,b in wants:
  kind,x,z,hp=b[:4]
  if kind<0 or hp<=0:continue
  if kind==23:kind=7
  model=kit[kind].copy()
  cells.objects.link(model)
  model.name='Supply %d'%i
  theta,phi,rho,dx,dy,dz,w=frames[kind]
  angle=theta*tau/360;yaw=phi*tau/360
  direction=ax.V((sin(yaw)*cos(angle),-cos(yaw)*cos(angle),sin(angle)))
  orient=(-direction).to_track_quat('-Z','Y')@Quaternion(ax.Z,rho*tau/360.)
  local=s[0]*.001*1.91+i*1.773
  swing=Quaternion(ax.Y,.48*sin(local*.83))@Quaternion(ax.X0,.16*sin(local))@Quaternion(ax.Z,.068*sin(local*.42))
  model.rotation_mode='QUATERNION'
  model.rotation_quaternion=swing@orient.inverted()
  radius=15.4*1.68
  d=.71+.29*sqrt(hp/1200.)
  scale=radius*1.88*d/w
  model.scale=[scale]*3
  model.location=ax.V((x,-z,19.+cos(local)*3.06))-model.rotation_quaternion@ax.V((dx,-dz,dy))*scale
  model.visible_shadow=False
  for material in model.data.materials:material.cycles.emission_sampling='NONE'
  ax.ring(ax.V((x,-z,6.4)),radius,low,.81,46)
  ax.ring(ax.V((x,-z,6.4)),radius*1.016,glow,.63,46,start=.07,end=tau*hp/1200.)
 return list(set(cells.objects)-old)
