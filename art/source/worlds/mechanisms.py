# SPDX-License-Identifier: GPL-3.0-or-later
"""Each item has a physical model as well as a separate, high-contrast HUD glyph."""
from monuments import *
def relic(r):
 n=r['id'];m=B()
 f,e,c,t,L,trim=palette(r)
 # Broad, gold-edged silhouettes are recognizable on the battle camera.
 if n in (1,7,9,28,51,57):
  if n in (1,51):
   m.flag(-6,-9,-4,red if n==1 else sky,24,16)
   m.bar((-6,-12,-4),(-6,10,-2),1.39,gold)
   m.slab([(-5,1),(-5,10),(13,7),(8,4),(12,1)],-2,.5,red if n==1 else paper)
  elif n in (7,57):
   m.column((0,0,0),[(-8,8),(-4,9),(2,7),(4,7),(12,2)],[fir,gold,red if n==7 else L,wheat],9)
   m.loop((0,0,4),12,1.4,gold if n==7 else sky,axis=(.47,.1,1))
   if n==57:m.loop((0,0,4),13,.96,gold,(.21,1,.27))
  elif n==9:
   for u in (-5,5):m.bar((u,-11,0),(u,11,0),2.4,plank,6)
   for z in (-6,6):m.bar((-7,z,1),(7,z,1),1.5,gold)
  else:
   m.stone(0,0,-3,11,10,paper,d=.8,n=8);m.loop((0,0,1),9,1.,gold)
 elif n in (3,4,5,12,20,26,30,38,39,44,46,54):
  if n in (12,38):
   m.lamp(0,0,-9,1.37,sky if n==12 else wheat)
   m.loop((0,0,15),4.,1.12,gold,front)
   if n==12:m.shard((0,0,-1),5,14,L)
  elif n==20:
   m.slab([(-7,2),(-4,-9),(4,-9),(7,2),(4,10),(-4,10)],-3,2,red)
   m.bar((0,7,0),(0,15,0),2.64,gold,6,1.2)
   for k in (-1,1):m.bar((k*5,0,1),(k*5,-13,1),1.62,plank)
  elif n==26:
   m.spoke((0,0,0),10,5,0,axis=up);m.column((0,0,0),[(0,3),(5,3)],red)
  else:
   hue={3:sky,4:amber,5:ivory,30:gold,39:blue,44:fir,46:L,54:silver}[n]
   shape=[(-10,4.5),(-7,7),(2,7),(6,3),(9,3),(10,4),(11,4),(13,3.4)]
   m.column((0,0,0),shape,[gold,hue,hue,brass,wheat,gold,plank],8,axis=(.24,.64,.77))
   m.loop((0,0,0),7.3,1.,gold,(.24,.64,.77),n=12)
   if n==44:m.bar((4,0,0),(12,1,6),2.2,gold,6)
   if n==30:
    for i in range(4):m.stone(-8+R(-3,3),R(3,9),4,2.,3.,L,n=4)
 elif n in (6,8,15,19,22,23,31,34,41,49,53):
  if n in (15,49):
   m.column((0,0,0),[(-13,.33),(-6,2.3),(6,2.8),(7,6),(11,6)],[silver,t,gold,wheat],6,axis=(.5,.82,.42))
   if n==49:
    for k in (-1,1):m.stone(5+k*3,9,5,2.8,4,ivory,n=5)
  elif n==19:
   for i in range(3):m.bar((-10+i*4,-5-2*i,-1),(2+i*4,10-2*i,2),1.94,ivory,6)
  elif n==31:
   for k in range(3):
    x,y,_=flat(5,k*tau/3);m.stone(x,y,-3,6.,8.,hide,n=6)
  elif n==8:
   m.slab([(-10,-8),(10,-8),(6,0),(-7,3)],-4,5,t)
   m.box(-1,-6,4.8,19,2,2,gold)
  else:
   for i in range(4):
    y=i*5-7.5
    m.box(0,y,0,18,4.6,2.85,(L if n in (22,41) else wood) if i%2 else t,bevel=.54)
   for j in (-1,1):m.box(j*6,0,2.34,1.63,22,1.3,gold)
   if n==41:m.slab([(2,10),(-5,0),(0,0),(-2,-11),(6,2),(2,2)],3.3,4.3,wheat)
   if n in (34,53):m.box(0,0,3,9,11,2.,slate if n==34 else red,bevel=.78)
 elif n in (10,16,21,24,25,29,33,40,42,43,48,50,59):
  if n==40:
   for d in (-1,1):
    m.loop((5*d,-6,0),3.5,1.22,gold)
    m.bar((4*d,-4,0),(-5*d,12,1),1.67,silver,5,.38)
   m.bar((0,0,-1),(0,0,3),2.,brass)
  elif n==25:
   m.shard((0,0,-6),10,19,trim,n=6);m.loop((0,0,0),11,1.,gold)
  else:
   m.bar((0,-13,0),(0,7,0),1.7,plank,7);m.bar((0,-14,0),(0,-10,0),2.2,gold)
   if n in (29,43,50):
    m.line([(-12,2,0),(-7,6,0),(2,7,0),(8,6,0),(12,1,0)],2.43,silver if n!=50 else sky,5,1.22)
    m.box(0,7,-2,5,5,5,gold,bevel=.46)
    if n==43:m.bar((0,6,0),(0,14,0),2.42,sky,6,.18)
   elif n in (16,42):m.box(0,7,-3,21,9,7,slate if n==42 else gold,bevel=1.3)
   elif n in (48,24,10):
    for u in (-1,1):m.line([(0,1,0),(4*u,4,0),(4*u,12,0)],1.86,wheat if n==48 else silver)
    if n==24:m.bar((-4,12,0),(-6,11,0),2.25,brass)
    if n==10:m.bar((0,-10,0),(-6,-11,0),1.6,silver)
   elif n==33:
    m.slab([(-2,-6),(6,-6),(3,14),(-2,14)],-1,1,silver)
    for j in range(6):m.box(5,j*3-5,0,3,2,1.,gold,a=-.61)
   elif n==21:
    m.bar((0,-10,0),(0,11,0),3.5,L,7)
    for j in range(4):m.bar((0,-5+3*j,3),(0,-5+3*j,4),1.,onyx)
   else:
    m.bar((-9,6,0),(9,6,0),2.18,gold)
    m.bar((9,6,0),(9,6,7),2.,red)
 elif n in (17,32,35,37,47,52,55):
  if n in (17,35):
   m.loop((0,7,0),5,1.56,gold)
   m.bar((0,2,0),(0,-12,0),1.68,gold)
   if n==17:
    for i in (-10,-6):m.bar((0,i,0),(6,i,0),1.46,gold)
   else:m.line([(0,-12,0),(5,-12,0),(9,-7,0),(7,-3,0)],1.55,silver,5,.78)
  elif n==32:
   m.column((0,0,0),[(-3,10),(0,11),(1,10),(2,8)],[brass,gold,ivory,onyx],12)
   m.slab([(-1,0),(0,8),(1,0),(5,-3),(0,-1)],2,3,red)
  else:
   m.spoke((0,0,0),10,8,1 if n==37 else 0,axis=up)
   m.column((0,0,0),[(0,2.6),(3,3)],trim)
   if n in (47,55):m.loop((0,0,-3),8,1.65,wood)
 elif n in (13,45,56):
  if n==45:
   for d in (-1,1):m.bar((d*6,-11,0),(d*6,11,0),1.41,plank)
   for j in range(5):m.box(0,-10+5*j,0,13,1.32,2.5,gold)
  else:
   for j in range(3):m.loop((0,2,1.74*j),8-j*.91,.95,gold if n==13 else L)
   m.line([(6,8,3),(10,-3,0),(0,-11,0),(-6,-9,0)],1.22,hide)
   if n==56:m.slab([(-7,-10),(-6,0),(-12,-4)],0,2,L)
 elif n in (11,14,18,27,36,58):
  if n==11:
   m.box(0,0,0,17,14,3.,fir)
   for x in (-9,9):m.bar((x,-10,1),(x,9,1),1.43,gold)
   m.bar((-9,8,2),(9,8,2),1.36,gold)
  elif n==14:
   for j in range(6):
    a=tau*j/6;s=flat(j*1.3,a)
    m.stone(s.x,s.y,.12*j,2+j,4+j,ivory if j%2 else hide)
  elif n==18:
   for j in range(3):
    v=flat(7,tau*j/3);m.stone(v.x,v.y,-2,5,8.,sky if j==1 else t,n=5)
  elif n==27:
   m.slab([(-8,-10),(10,-6),(-6,11)],-2,1,paper)
   m.bar((-7,-11,2),(-7,12,2),1.25,gold)
   m.bar((-7,-9,1),(10,-7,1),1.26,plank)
  elif n==36:m.lamp(0,0,-7,1.28,sky)
  else:
   m.column((0,0,-8),[(0,.3),(10,11),(22,.2)],[trim,L],5)
   m.loop((0,0,1),11.5,1.,gold,(.43,.2,1))
 else:raise ValueError(n)
 m.loop((0,0,-6),18.2,1.12,gold,n=30)
 return m

def marks(row):
 # Unique meshes and object names have stable logical roles in the Godot host.
 f,e,c,t,L,trim=palette(row)
 result=[]
 for i in range(2):
  b=B();light=gold if i==0 else sky
  r=1 if i==0 else .83
  b.column((0,0,0),[(-2,13),(1,14),(2,12),(3.6,11),(5.7,9),(6.2,6),(12.,4)],[ink,light,fir,onyx,light,brass],10)
  for j in range(4):
   a=pi/4+pi*j*.5
   b.line([flat(9,a,4),flat(13,a,18),flat(8,a,24)],1.27,brass,5,.65)
  b.column((0,0,10),[(0,.51),(10,6),(12,6),(22,.52)],[light,ivory,light],5)
  b.loop((0,0,18),11.,.82,light,(0,1,.48))
  result.append((f'Beacon{i}',b,2+i,0))
 result.append(('Relic',relic(row),6,13))
 b=B()
 for y in (-9,1):
  for s in [-1,1]:b.slab([(0,y-5),(s*12,y+2),(s*12,y+8),(0,y+1)],-1.8,2,sky if y>0 else blue)
 b.loop((0,0,-5.5),18.5,1.12,sky,n=30)
 result.append(('Rush',b,7,13))
 return result
def lock(row,index):
 n=row['id'];f,e,c,t,L,trim=palette(row)
 rx,rz=row['radii'];profile=row['profile']
 # Local +X follows the current. South is negative Y.
 base=B();part=B();barrier=B()
 for side in (-1,1):
  for end in (-1,1):
   x=rx*.73*end;y=rz*side
   h=(11 if profile=='gate' else 5)
   base.column((x,y,-1),[(0,5.5),(h,5),(h+1,5.1),(h+4,3),(h+5,3.4),(h+11,.74)],[c,brass,fir,gold,trim],7)
 for side in (-1,1):
  y=rz*side
  if profile=='gate':
   base.box(0,y,-2,rx*2+2,6,7,mix(c,t,.54),bevel=1)
   for k in (-1,1):base.box(rx*k,0,.05,2,rz*1.98,.65,t)
  elif profile in ('flow','cart','wind','spring','slide','arc','fire'):
   for j in range(3):
    x=(j-1)*rx*.67
    base.slab([(x-10,y-side*8),(x+.2,y-side*10),(x+8,y-side*6),(x-1,y-side*2)],-.5,.45,mix(trim,t,.47))
 if profile=='gate':
  # A separate leaf fits the exact same footprint as the C++ mask.
  if n in (3,5,29,31,33,43,53):
   color=L if n in (3,43,53) else t
   for i in range(7):
    for j in range(5):
     x=(j-2)*rx*.4;y=(i-3)*rz*2/7
     if n in (3,31,53):
      barrier.box(x,y,-2,rx*.397,rz*.277,R(2.2,3.6),tilt(color,R(.64,1.03)),bevel=.52)
     else:barrier.shard((x,y,-1.),R(6,12),R(11.,22),tilt(color,R(.72,1.21)),R(-7,7),R(-5,5))
   if n in (3,31,53):barrier.box(0,0,-.44,rx*2,rz*2,.68,amber if n!=31 else ink)
  elif n in (4,10,16,20,40,49):
   for j in range(5):
    x=(j-2)*rx*.39
    if n in (4,40):
     hue=L if n==40 else wood
     barrier.line([(x,-rz,3),(x+6,-rz*.4,9),(x-5,1,12),(x+5,rz*.42,8),(x,rz,5)],6.8,hue,6,4.1)
     for sign in (-1,1):barrier.bar((x,1,6),(x+8,sign*24,17),3.,mix(hue,t,.5),6,2.)
    elif n==20:
     for k in range(7):barrier.stone(x+R(-4,4),(k-3)*rz*.278,1,11,R(6,13),one([L,t,c,amber]),n=5)
    elif n==49:
     barrier.line([(x,-rz,4),(x+2,-rz*.5,11),(x,0,14),(x-2,rz*.5,11),(x,rz,5)],4.56,ivory,7,2.)
     barrier.stone(x,-rz*.86,3,6.,8.,hide)
    else:
     barrier.bar((x,-rz,4),(x,rz,6),6.21,tilt(plank,R(.63,1.2)),8,5.36)
     for k in [-1,1]:barrier.bar((x,k*rz*.66,5),(x,k*rz*.74,5),6.38,bark,8)
  elif n in (8,19,23,25,42,47):
   for j in range(5):
    for k in range(4):
     x=(k-1.5)*rx*.46;y=(j-2)*rz*.392
     if n==25:barrier.shard((x,y,-1),12,R(17,38),t)
     elif n in (8,47):barrier.box(x,y,-3.,rx*.47,rz*.39,R(12,19),mix(c,t,R(.25,.81)),bevel=2)
     else:barrier.stone(x,y,1.,R(11,16),R(12,23),silver if n==23 else mix(c,t,R(.31,.87)),d=.9,n=6)
  elif n in (32,45,55,59):
   for j in range(9):
    barrier.box((j-4)*rx*.22,0,-1,rx*.217,rz*1.97,10.,tilt(plank,R(.72,1.2)),bevel=1.12)
   for k in (-1,1):
    barrier.box(0,k*rz*.61,8.,rx*2,4,5,onyx,bevel=.84)
    for j in range(8):barrier.box((j-3.5)*rx*.24,k*rz*.61,12,2,2,1.7,gold)
   if n in (55,59):
    for j in range(6):
     if n==55:barrier.loop(((j-2.5)*14,-3,13),8.,1.46,slate,front if j%2 else up,n=14)
     else:barrier.column((0,(j-2.5)*rz*.32,10),[(0,5),(5,5),(14,.3)],[slate,gold],4)
   if n==59:
    for s in (-1,1):
     barrier.box(15*s,0,8.,6.,rz*2,19,ink,bevel=1.1)
     for j in range(-5,6):
      y=j*rz*.176
      barrier.box(15*s,y,13.,8.,6.,15.,tilt(brass,1+.08*(j%2)),bevel=.89)
      barrier.column((15*s,y,27),[(0,3.7),(9,.1)],[steel],4)
     barrier.box(15*s,0,19,9.,rz*2,3.,red)
     base.box(0,rz*s,-1.,25,14,21,c,bevel=.93)
     base.box(0,rz*s,20.,29,17,3.,t)
     base.lamp(0,rz*s,23,1.,red)
   elif n==55:
    for s in (-1,1):
     barrier.line([(rx*s*.58,-rz,8),(rx*s*.72,0,18),(rx*s*.5,rz,12)],4.2,wood,7)
     barrier.bar((rx*s*.6,-rz,13),(rx*s*.55,rz,26),1.33,brass)
     for j in range(6):barrier.bar((rx*s*.64,j*12-32,7),(rx*s*.76,j*12-32,19.),1.5,wood)
    barrier.flag(21,0,10,red,23,14)
  else:raise ValueError(('unmodelled gate',n))
 if profile in ('burst','spin','sink','wave','portal','launch'):
  for k in range(12):
   a=tau*k/12
   part.slab([(cos(a+u)*rx*v,sin(a+u)*rz*v) for u,v in [(0,.67),(.21,.67),(.4,.57),(.09,.62)]],-.3,.77,mix(trim,ivory,.27))
  if profile=='portal':
   for sign in [-1,1]:
    base.shard((0,rz*.69*sign,-3),7,21,L,4,sign*3)
    base.shard((0,rz*.69*sign,-3),5,14,trim,-7,-sign*3)
 elif n==24:
  for y in [-7,7]:base.box(0,y,0,rx*2,1.67,1.3,steel)
  for j in range(-11,12):base.box(j*rx/11,0,-1.,3,19,2.08,wood)
  part.box(0,0,1,24,19,7,slate)
  part.box(0,0,6,27,21,3,plank,bevel=.7)
  for i in [-1,1]:
   for j in [-1,1]:part.column((9*i,8*j,3),[(-3,3.6),(4,3.6)],ink,6,axis=(0,1,0))
  for _ in range(6):part.stone(R(-9,9),R(-8,8),8.,6.,6.,t,n=5)
 elif n in (35,50):
  for i in range(6):
   if n==35:part.box((i-2.5)*7,0,-1,6.7,31,4.,plank,bevel=1.)
   else:part.stone((i-2.5)*7,0,-2.,11.,6.,t,d=1.57,n=6)
  for s in (-1,1):part.box(0,12*s,2.3,42,2,1.6,brass)
  part.flag(-16,11,3.,red,22,13)
 elif n==9:
  part.stone(0,0,3,12.,17.,t,n=8)
  for i in range(4):part.stone(R(-16,-7),R(-14,14),1.,6.,6.,c,n=5)
 elif n==21:
  for j in range(8):
   x=(j-3.5)*20;part.bar((x,0,1),(x+15,0,3),2.15,L,6)
   part.bar((x,0,1),(x+2,0,1.3),2.46,hide,5)
 elif n in (1,27,37,52):
  part.spoke((0,0,2),12,6,2,up)
 elif n in (10,55):
  part.bar((-rx*.89,0,2),(rx*.89,0,2),2.3,brass if n==55 else bark)
  for i in range(-6,7):part.loop((i*rx*.14,0,3),4.3,.88,steel if n==55 else hide,n=10)
 elif n==56:
  part.line([(-51,0,2),(-26,13,6),(0,15,10),(27,14,6),(51,0,2)],1.3,L,5)
 else:
  # Local spindles mark the active end of a channel, never the whole map.
  for j in range(3):
   a=tau*j/3
   part.slab([(cos(a+u)*v,sin(a+u)*v) for u,v in ((0,3),(.46,12),(1.22,8),(.87,3))],-.51,.87,one([trim,t,gold]))
 return base,barrier,part
