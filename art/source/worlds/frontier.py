# SPDX-License-Identifier: GPL-3.0-or-later
"""Shoreline art direction. Follow the medial axis of the actual inner banks."""
from groves import *
from math import atan2
import numpy as np
def hoodoo(b,c,t,height,ratio=1.):
 r=height*R(.26,.45)
 levels=[(-height*.39,r*1.32),(.13*height,r*1.12),(.18*height,r*.83),(.43*height,r*.69),(.47*height,r*.75),(.56*height,r*.76),(.61*height,r*.57),(.81*height,r*.63),(.84*height,r*.89),(.95*height,r*.8),(height,r*.57)]
 k=8
 profile=[R(.66,1.19) for i in range(k)];d=R(.6,1.15)
 for j,(h,radius) in enumerate(levels):
  face=[]
  for i,p in enumerate(profile):
   a=i*tau/k+.023*j
   face.append((cos(a)*p*radius*ratio+height*.065*sin(j*.39),sin(a)*p*radius*d,h+R(-.63,1.14)))
  if j:
   tint=tilt(mix(c,t,[.4,.11,.45,.21,.75,.55,.18,.4,.38,.74,.93][j]),R(.86,1.06))
   b.bridge(last,face,tint,True)
  else:b.face(face[::-1],c)
  last=face
 b.face(face,mix(c,t,.81))
def short_house(b,c,t,L):
 b.box(0,0,-7,17,13,10.2,c)
 b.box(0,0,3.,15,12,8.,mix(c,t,.73),bevel=.53)
 b.box(0,0,11.,18,14,1.7,t)
 for j in range(5):b.box(j*3.12-6.2,-5,12.4,3.,9,.84,red if j%2 else paper)
 for i in [-1,1]:b.box(i*5.5,-6.5,5.,3.,1.1,4.,amber)
 b.box(0,-6.1,3.,4.7,.73,7.,bark)
 b.stone(5,2,12.8,3.,6.,L,n=6)
def parapet(b,c,t):
 r=R(17,29)
 b.box(0,0,-8,22,12,r,c,bevel=.72)
 for z in range(0,int(r-8),5):
  for s in (-1,1):
   for i in range(3):
    b.box((i-1)*6.8+(z%2-.5)*2,6.1*s,z,6.68,.83,4.86,tilt(mix(c,t,.43),R(.8,1.27)),bevel=.32)
 for k in range(3):
  b.box((k-1)*8,0,r-8,6,12,5.8,t,bevel=.55)
 if R(0,1)<.27:b.lamp(1,2,r-3,.73,amber)
def logpile(b,c,t,h=1):
 for j in range(3):
  y,z=(j*5-2.5 if j<2 else 0),j//2*5+1.1
  x=R(-4,4)
  b.bar((x-16,y,z),(x+12,y,z+1.8),3.6,tilt(c,R(.76,1.21)),7,3.)
  b.bar((x-16,y,z),(x-16.2,y,z),2.84,t,7)
  b.bar((x+12,y,z+1.8),(x+12.2,y,z+1.8),2.5,t,7)
 for x in (-9,7):b.loop((x,0,3),6.9,.72,brass,right,n=10)
def shell(b,c,t,h):
 for j in range(5):
  a=j*.6
  b.shard((0,0,-3),3.52,h*sin(a)+3,mix(c,t,.55),h*cos(a)*.65,2,n=5)
def bankhouse(b,t,c):
 b.column((0,0,-6),[(0,9),(19,9),(21,11),(24,11)],[c,plank,t],6)
 b.column((0,0,18),[(0,13),(8,2)],red,6)
 b.lamp(0,0,26,.67)
def plant_edge(b,L,c,n):
 # Low leaf clusters and debris blend hard cliff edges with the upper cover.
 for j in range(6):
  a=tau*j/6;w=R(1,3)
  p=X(0,0,-1);v=flat(R(6,10),a,R(4.,11));k=flat(w,a+pi/2)
  tint=mix(c,L,R(.39,1))
  b.face([p,v*.53-k,v,v*.47+k],tint)
  b.face([p,v*.47+k,v,v*.53-k],tilt(tint,.68))
def front(row,h,dist,D,occupied):
 n=row['id'];f,e,c,t,L,trim=palette(row)
 b=B();villas=B();sprigs=B()
 # Deterministic Poisson thinning. Sample within playable field first, including
 # the tiny inland shelves that rejection sampling otherwise tends to miss.
 field=-D[144:864,300:1500]
 cx,cz=row['points'][8]
 forest=n in (4,7,10,20,21,22,30,38,44,56)
 masks=np.zeros((720,1200),bool)
 xs=np.arange(1200);zs=np.arange(720)[:,None]
 masks|=(xs-cx)**2+(zs-cz)**2<72**2
 for i,(x,z) in enumerate(row['points'][:8]):
  r=[54,54,64,59,41,41,49,49][i]
  masks|=(xs-x)**2+(zs-z)**2<r*r
 if row['profile']=='gate':
  for j,(x,z) in enumerate(row['points'][4:6]):
   masks|=(xs-x)**2+(zs-z)**2<70**2
 candidates=[]
 for x in range(15,1188,8):
  for z in range(14,708,8):
   if masks[z,x] or not 10<field[z,x]<78:continue
   if x<43 or x>1156 or z<27 or z>689:continue
   priority=min(27.,float(field[z,x]))+R(-10,9)
   # Bias toward islands around battle lanes.
   priority+=10 if (176<x<1010 and 90<z<622) else 0
   candidates.append((-priority,x,z))
 k=0
 goal=115 if forest else 84
 if n==59:goal=110
 for _,x,z in sorted(candidates):
  if masks[z,x]:continue
  if n==59 and any(hypot(x-a,z-b)<19 for a,b in [(486,150),(488,333),(705,408),(697,587),(785,245),(925,247),(257,222),(1054,189)]):continue
  if any(hypot(x-a,z-b)<r for a,b,r in occupied):continue
  inland=dist(x,z)*-1.
  span=21 if n==59 else (25 if forest else 31)
  r=rnd.randint(span,span+12)
  y1=max(0,z-r);y2=min(720,z+r+1);x1=max(0,x-r);x2=min(1200,x+r+1)
  masks[y1:y2,x1:x2]|=(xs[x1:x2]-x)**2+(zs[y1:y2]-z)**2<r*r
  h0=h(x,z)
  # The longest of sixteen diameters orients logs, streets and barriers.
  dirs=[]
  for a in np.arange(0.,pi-.001,pi/8):
   score=sum(min(-dist(x+j*cos(a),z-j*sin(a)),19.) for j in (-18,-12,12,18))
   dirs.append((score,float(a)))
  score,yaw=max(dirs)
  size=min(41.,max(12.,(inland-3)*1.31))*R(.86,1.14)
  if z>459:size*=.8
  q=B()
  if n==59:
   if score>36 and k%5!=0:parapet(q,c,t)
   elif k%5==0:bankhouse(q,t,c)
   else:short_house(q,c,t,L)
   yaw=round(yaw/(pi*.5))*pi*.5
  elif n in (1,6,9,18,24,27,31,34,42,45,51,52):
   if k%7==0 and inland>20 and all(hypot(x-a,z-b)>32 for a,b,_ in occupied):short_house(q,c,t,L)
   elif k%5==0:cactus(q,malachite)
   else:hoodoo(q,c,t,size*R(.69,1.42),R(.84,1.48))
  elif n in (4,7,20,38,56):
   if k%5==0 and n in (7,56):palm(q,L,size)
   elif k%4==0:bush(q,L)
   else:canopy(q,tilt(L,R(.6,1.24)),size*.94,n in (4,7,56))
  elif n in (10,16,44):
   if k%4==0 or n==16:logpile(q,wood if n==10 else c,t)
   elif n==44:snag(q,slate,size)
   else:pine(q,L,size*1.4)
  elif n in (17,22,21,30,36,39):
   if n==39:palm(q,L,size)
   elif n==30:bush(q,L,True)
   elif n==17 and k%6==0:localhouse(q,fir,paper,False)
   else:reed(q,L,size,n==21)
  elif n in (14,40):
   if k%3==0:shell(q,L,paper,size*.69)
   else:coral(q,one([L,red,trim,t]),size*.86)
  elif n==55:
   if k%5==0:
    q.flag(0,0,0,paper,29,16)
    q.column((0,0,0),[(-6,6),(3,7),(5,5)],wood,8)
    q.bar((-14,0,21),(14,0,21),1.1,plank)
   elif k%4==0:logpile(q,wood,t)
   else:
    for i in range(4):q.box(-8+i*5,0,-4,4.84,R(13,22),7,one([wood,plank,hide]),R(-.28,.23))
    q.box(-3,-4,3.,6.,6.,6.,plank,bevel=.4)
  elif n==12:
   mushroom(q,one([L,trim,t]),size*1.14)
  elif n in (8,11,19,28,32,37):
   if k%4==0:palm(q,L,size)
   elif k%5==0:shell(q,t,ivory,size)
   else:hoodoo(q,c,t,size,.84)
  elif n in (13,57):
   for i in range(3):
    q.stone(R(-4,5),R(-4,5),R(-3,4),R(6,12),size*R(.42,.86),mix(c,t,R(.27,.57)),n=7)
   if k%9==0:q.flag(0,0,9,trim,24,16)
  elif n==49:
   if k%3==0:fossil(q,L,size*.82)
   else:q.stone(0,0,-3,12,size*.89,mix(c,t,.45),n=7)
  elif n in (23,46,54):pine(q,fir,size*1.36,True)
  elif n in (3,26,41,53) and k%3==0:
   q.column((0,0,-5),[(0,10),(size,6),(size+2,6)],[slate,L],6)
   for i in range(3):q.shard(flat(5,i*tau/3,size*.72),2.1,size*.58,L,0,1)
  else:grow(q,n,c,t,L,size)
  anchor=(x,-z,h0-2)
  b.add(q,anchor,scale=sight_scale(row,q,anchor,yaw),a=yaw)
  k+=1
  if k>=goal or len(b.v)>54500:break
 # Dense but tiny shoreline accents are explicitly non-blocking.
 for i in range(2700):
  x=R(1,1199);z=R(1,718)
  if -9.6<dist(x,z)<-2.8:
   q=B()
   if forest or n in (8,11,14,17,19,28,30,32,36,38,39,40,41,56,59):plant_edge(q,L,t,n)
   elif n in (5,15,25,29,33,35,43,48,50,54,58):
    q.shard((0,0,-3.),R(2.6,4.),R(6.,13),mix(t,L,.45),2.,1.)
   elif n in (3,26,44,53):
    q.shard((0,0,-5.),3.,9,one([c,L]),2.,3.)
   else:q.stone(0,0,-2.,R(3.,6.),R(4.,10.),mix(c,t,.61),n=4)
   sprigs.add(q,(x,-z,h(x,z)-1.5),a=R(0,tau))
  if len(sprigs.v)>6850:break
 # Linked streets and walls on the final map, following the narrowest banks.
 if n==59:
  for x,z in [(486,150),(488,333),(705,408),(697,587),(785,245),(925,247),(257,222),(1054,189)]:
   if dist(x,z)>-5 or any(hypot(x-a,z-b)<21 for a,b,_ in occupied):continue
   q=B()
   q.column((0,0,-6),[(0,9),(21,10),(24,12),(28,12)],[c,t,slate],8)
   for j in range(6):
    v=flat(9,tau*j/6,20);q.box(v.x,v.y,20,5,5,5,t,a=j*tau/6)
   q.flag(0,0,22,red,19,11);villas.add(q,(x,-z,h(x,z)-3))
 return b,sprigs,villas
