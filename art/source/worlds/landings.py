# SPDX-License-Identifier: GPL-3.0-or-later
"""Small outposts and strandline fragments for the far banks.
Set dressing stays on protected crowns. No hidden colliders.
"""
from groves import *
import numpy as np

# The surrounding material culture carries through into the zoom camera.
SCENES={
 1:'windsock', 3:'forge', 4:'longhouse', 5:'evaporator', 6:'flume', 7:'canoe',
 8:'quarry', 9:'climber', 10:'logcart', 11:'net', 12:'potion', 13:'sundish',
 14:'outrigger',15:'quarry',16:'logcart',17:'thatch',18:'flume',19:'daymark',
 20:'lantern',21:'drum',22:'basket',23:'igloo',24:'minecart',25:'well',
 26:'retort',27:'kite',28:'well',29:'minecart',30:'skep',31:'kiln',32:'daymark',
 33:'quarry',34:'net',35:'sled',36:'barge',37:'sloop',38:'peat',39:'awning',
 40:'diver',41:'coil',42:'kiln',43:'weather',44:'ember',45:'climber',46:'igloo',
 47:'shrine',48:'resonator',49:'excavation',50:'whaler',51:'awning',52:'kite',
 53:'forge',54:'sled',55:'cache',56:'longhouse',57:'rover',58:'resonator',59:'watch'
}

def folded(b,p,q,r,c):
 b.face([p,q,r],c)
 b.face([r,q,p],tilt(c,.87))

def skiff(b,kind,cloth,paint):
 # Slender clinker boat, thwarts, helm, rudder and a furled pennant.
 hw=6.45 if kind not in ('whaler','canoe') else 4.9
 hull=[(-18,0),(-14,-hw*.86),(-6,-hw),(11,-hw),(19,0),(11,hw),(-6,hw),(-14,hw*.86)]
 for k in range(4):
  j=.83+.057*k
  b.slab([(u*j,v*j) for u,v in hull],k*1.88-1.3,k*1.88+.61,[bark,paint,wood,paper][k])
 b.slab([(x*.93,y*.84) for x,y in hull],6.2,6.6,bark)
 for x in [-10,-6,-2,2,6,10]:b.box(x,0,6.62,3.51,hw*1.46,.43,plank if x!=-10 else wood)
 for x in [-8,7]:b.box(x,0,7.,2.31,hw*2.08,1.1,hide)
 if kind in ('outrigger','diver','sloop'):
  if kind!='sloop':
   b.bar((-13,-11,2),(14,-11,2.6),1.72,paint,6)
   for x in (-8,7):b.bar((x,0,8.1),(x,-11,3.),.72,wood)
  b.bar((2,-1,6),(2,6.5,32),.76,bark,6)
  b.bar((-12,-2,9),(3,-1,11),.62,plank)
  for i in range(4):
   def clothpt(j,side):
    t=j/4.
    return (2.-side*14.6*(1.-t),-.8+7.*t-1.63*sin(t*pi)-side*(1.-t),11+19.8*t-side*1.82*(1.-t))
   for face in [[clothpt(i,1),clothpt(i,0),clothpt(i+1,0)],[clothpt(i,1),clothpt(i+1,0),clothpt(i+1,1)]]:
    if i==3 and face[2]==face[1]:continue
    folded(b,*face,cloth if i!=1 else paper)
  folded(b,(4,-.9,11),(15,-1,9),(3,5,26),ivory)
 elif kind=='whaler':
  b.box(-3,0,6.9,8,8,5,amber,bevel=.4)
  b.box(-3,0,11.8,9,9,1.9,wheat)
  b.lamp(6,0,7,.55,amber)
  b.flag(-11,0,6,amber,16,7)
 else:
  for i in (-1,1):
   b.bar((-8,i*3,7.8),(8,i*10,8.3),.7,paper,5)
   b.bar((8,i*10,8.3),(12,i*12,8.5),1.32,paint,5)
  b.lamp(10,0,7,.49)

def camp(b,n,role,c,t,plant,coat):
 cloth=one([red,amber,hide]) if n not in (3,13,20,27,44,51,52,53) else one([lake,blue,ivory])
 if role in ('outrigger','whaler','canoe','diver','barge','sloop'):
  for i in (-1,1):
   b.box(i*9,0,-7,4.5,17,9.,wood)
   for j in (-1,1):b.bar((i*12,j*8,-7),(i*12,j*8,5),1.3,bark,6)
  skiff(b,role,red if n==14 else cloth,amber if n==50 else fir)
 elif role in ('rover','minecart','logcart'):
  for j in (-1,1):
   b.box(0,j*6,-2,34,1.36,4,steel)
   for i in (-1,1):
    b.box(i*7,0,-5,3.2,19,5.,bark)
    b.column((i*8,j*7,3.8),[(-1.4,4.4),(1.2,4.4),(1.3,2.46),(1.85,2.27)],[onyx,brass,steel],8,axis=(0,j,0))
  b.box(0,0,4.,23,13,2.1,wood if n!=57 else steel,bevel=.46)
  if role=='rover':
   b.box(-6,0,5.,11,12,7,ivory,bevel=1.)
   b.box(-6,-6.1,8.,9,.83,3.,fir)
   b.bar((-7,0,9),(-7,0,18),.71,steel,5)
   b.column((-7,0,18),[(-2,1.),(.7,6.),(1.6,6.),(2,4.)],[steel,silver,blue],8,axis=(.61,.21,.78))
   for i in range(3):
    for j in (-1,1):b.box(2+3*i,j*5,7.,2.78,9.53,1.4,blue)
   b.flag(-11,4,8.,red,18,11)
  elif role=='minecart':
   b.box(0,0,6,21,11,8,bark)
   for k in [7.,11.]:b.box(0,0,k,23,12,1.46,brass)
   for j in range(5):b.shard((R(-7,7),R(-4,4),11),3.1,R(5,12),mix(t,plant,.57),R(-3,3),R(-3,3))
  else:
   for i in range(5):
    y=(i%3-1)*5+2.5*(i//3)
    z=8.5+i//3*5.2
    b.bar((-15,y,z),(15,y,z),2.66,plank,7)
    b.bar((15,y,z),(15.4,y,z),2.19,ivory,6)
   for x in [-7,7]:b.loop((x,0,9),8.21,.71,wheat,right,n=9)
 elif role in ('sundish','weather','coil','resonator'):
  b.column((0,0,-9),[(0,11),(10,10),(12,11),(14,8),(17,6),(19,7),(22,4)],[c,plank,steel,fir,coat,steel],8)
  if role=='resonator':
   for i in range(6):
    v=flat(6.,i*pi/3.,10.)
    b.shard(v,2.6,R(9,23),plant if i%2 else t,v.x*.56,v.y*.56)
   b.loop((0,0,18),11,.84,gold,n=13)
  elif role=='coil':
   b.column((0,0,12),[(0,3),(16,4),(19,2)],[malachite,steel],8)
   for i in range(4):b.loop((0,0,14+3.6*i),5.6+i*.62,1.24,amber,n=10)
   b.column((0,0,29),[(0,3.),(3,5.),(7,2.)],[brass,gold],8)
  else:
   axis=Vector((.44,-.37,.8)).normalized()
   b.column((0,0,14),[(0,3),(5,11.7),(6.2,12),(6.6,11),(5.8,8),(4.7,.2)],[brass,slate,silver,ivory,steel],12,axis=axis)
   b.bar((0,0,15),axis*14+X(0,0,14),.67,gold)
   b.flag(-11,4,0,cloth,22,10)
 elif role in ('windsock','kite','climber','awning','excavation'):
  b.box(0,0,-6,22,17,7.2,tilt(c,.9),bevel=.83)
  rope=mix(paper,cloth,.34)
  for i in range(5):
   x=-12+i*4.8
   for j in (-1,1):
    a=14.5 if role=='awning' else 2.
    b.face([(x,0,18),(x+4.8,0,18),(x+4.8,j*10,a),(x,j*10,a)][::j],ivory if i%2 else rope)
  if role=='awning':
   for i in (-1,1):
    for j in (-1,1):b.bar((i*10,j*9,0),(i*10,j*9,16),.81,wood,5)
   for i in range(3):b.column((-6+i*6,-6,1),[(0,2),(3,3),(5,2),(6,3)],one([plank,blue,bark]),6)
  else:
   for j in (-1,1):
    folded(b,(j*12,0,18),(j*12,10,2),(j*12,-10,2),hide)
    b.bar((j*12,0,18),(j*12,-10,1.),.62,wood,5)
  if role=='windsock':
   b.bar((-11,4,-3),(-11,4,28),.86,bark)
   b.column((-10,4,26),[(0,4.),(4,3.55),(9,3.),(13,2.6),(17,2.)],[red,ivory,red,ivory],8,axis=(1.,-.24,.29))
  elif role=='kite':
   b.line([(-11,-4,0),(-15,0,14),(-9,4,30)],.37,bark,4)
   for k in range(4):
    a0=k*pi*.5
    folded(b,(-9,4,30),flat(10,a0)+X(-9,4,32),flat(10,a0+pi*.5)+X(-9,4,32),cloth if k%2 else gold)
  else:b.flag(-12,6,0,cloth,24,10)
 elif role in ('sled','igloo'):
  if role=='igloo':
   b.column((0,0,-6),[(0,13),(7,13),(11,12),(15,10),(18,7),(19,3)], [t,silver,t,silver,ivory],9,dapple=True)
   b.box(0,-12,-3,10,10,11,silver,bevel=1)
   b.box(0,-17.11,0,6.,.8,6.,bark)
   b.flag(-9,3,6.,amber,17,8)
  else:
   for i in (-1,1):
    b.line([(-14,6*i,1),(10,6*i,1),(16,6*i,5),(16,6*i,8)],1.2,wood)
    for j in (-1,1):b.bar((j*9,6*i,-4),(j*9,6*i,6),1.12,plank,5)
   for i in range(6):b.box(-10+i*4,0,5.,3.8,14.,1.3,plank)
   b.box(-4,0,6.,9.,9.,8.,amber,bevel=.8)
   b.box(5,0,6.,6.,10.,5.,fir,bevel=.72)
   b.flag(-10,5,4,amber,19,8)
 elif role in ('quarry','cache','basket','net','peat'):
  for i in range(5):
   u=(i%3-1)*7+(i//3)*3.5;z=(i//3)*7.4
   if role in ('basket','peat'):
    b.column((u,0,z-3),[(0,2.),(4,3.3),(10,3.7),(11,2.)],[wood,hide,paper],6)
   else:
    b.box(u,0,z-1.,6.87,10,8.,plank if n==55 else mix(t,c,.37),bevel=.4)
    if n==55:
     for v in (-2,2):b.box(u+v,0,z-.7,1.,10.56,8.1,brass)
  if role=='net':
   for i in [-1,1]:b.bar((13*i,5,-5),(13*i,5,24),.79,bark,5)
   for k in range(9):b.bar((-13+k*3.25,5,23),(-13+k*3.25,5,12),.41,ivory,4)
   for k in range(4):b.bar((-13,5,14+k*3),(13,5,14+k*3),.42,paper,4)
  else:b.flag(-9,7,-2,cloth,24,10)
 elif role in ('longhouse','thatch','watch','shrine'):
  localhouse(b,one([fir,cloth,red]) if n==59 else mix(plant,slate,.31),t)
  b.flag(-9,6,9,cloth,19,8)
  if role=='watch':b.lamp(10,-6,3,.77,gold)
 elif role in ('well','flume','daymark','drum','lantern','evaporator'):
  b.column((0,0,-6),[(0,10),(9,9),(12,10),(13,9),(13,7.4),(9,7.2)],[c,t,ivory,t,c],8)
  b.column((0,0,3.2),[(0,7.3),(.95,7.3)],lake,8)
  for i in (-1,1):
   b.bar((9*i,0,0),(9*i,0,22),1.4,wood,5)
   if role in ('lantern','drum','daymark'):b.lamp(9*i,0,17,.62,amber)
  if role=='daymark':
   b.column((0,0,4),[(0,6),(6,5.8),(11,5),(16,4.),(21,5),(23,6),(27,5),(31,1.)],[red,ivory,red,ivory,fir,wheat,red],8)
  elif role=='drum':b.column((0,5,16),[(0,6),(2,7),(7,7),(9,6)],[red,hide,red],9,axis=front)
  else:
   b.bar((-12,0,22),(12,0,22),1.1,plank)
   if role in ('well','flume','evaporator'):
    b.bar((0,0,22),(0,0,11),.42,bark,4)
    b.column((0,0,7),[(0,2.),(4,3.1),(5,3.1)],brass,7)
   else:
    for i in (-1,0,1):b.lamp(i*5,0,9,.72,red)
 else:
  # Stone kiln, furnace, apiary or alembic.
  b.column((0,0,-6.),[(0,12),(8,11),(13,10),(17,9),(21,7),(23,5),(26,5),(27,3),(24,3)],
     [c,mix(t,plant,.35),t,c,brass,bark,brass,ink],9)
  for i in range(3):
   b.box((i-1)*4.1,-9,1,4.,1.1,6.,gold if role in ('forge','kiln','ember') else plant)
  if role in ('retort','potion'):b.lamp(0,0,18,.82,plant)
  if role=='skep':
   for i in range(4):b.loop((0,0,4+i*3.2),11-i*.9,1.65,gold,n=9)
  else:b.flag(-10,0,4,cloth,18,8)

def dress(row,h,dist,occupied):
 state=rnd.getstate()
 n=row['id'];role=SCENES[n]
 rnd.seed(518337+n*635)
 f,e,c,t,L,trim=palette(row)
 town=B()
 shards=B()
 focus=row['points'][8]
 exclusions=list(zip(row['points'],[73,73,62,64,95,95,44,44,79]))
 sites=[]
 # Keep clear even with a shutter in motion. Prefer broad, level spots where
 # long objects can align with the contour, and protected space between cliffs.
 for x in range(39,1170,9):
  for z in range(37,692,9):
   inland=-dist(x,z)
   if inland<15 or inland>80:continue
   if any(hypot(x-u,z-v)<r for (u,v),r in exclusions):continue
   clearance=min([hypot(x-u,z-v)-w for u,v,w in occupied]+[65])
   if clearance<8:continue
   elev=h(x,z)
   choices=[]
   for a in [0.,.58,-.58,1.125,-1.125]:
    edge=[]
    for shift in (-1,1):
     for side in (-1,1):
      px=x+shift*12.*cos(a)-side*6.4*sin(a)
      pz=z-shift*12.*sin(a)-side*6.4*cos(a)
      edge.append((h(px,pz),dist(px,pz)))
    if max(pair[1] for pair in edge)>-1:continue
    spread=max(abs(q[0]-elev) for q in edge)
    choices.append((spread+2.*abs(a)+R(0.,1.),a,max(q[0] for q in edge)))
   if not choices:continue
   cost,yaw,highest=min(choices)
   extra=24. if 164<x<1036 and 91<z<634 else 0.
   if role in ('sloop','whaler','outrigger','diver','net'):extra-=.7*abs(20-inland)
   score=R(-12.,15.)+extra+min(18.,clearance)-cost-abs(26.-inland)*.3
   sites.append((-score,x,z,max(elev,highest-2.1),yaw))
 placed=[]
 for _,x,z,y,a in sorted(sites):
  if any(hypot(x-u,z-v)<283 for u,v in placed):continue
  q=B();camp(q,n,role,c,t,L,trim)
  factor=R(1.02,1.22) if min(-dist(x,z),21.)>18 else R(.9,1.07)
  # Short stepped plinth keeps the diorama grounded on sloping shelves.
  b=B();b.box(0,0,-9.1,27,15,9.18,mix(c,t,.44),bevel=.84)
  if role in ('outrigger','whaler','barge','canoe','sloop','diver'):
   for u in (-1,1):b.box(0,u*6.,-.8,31.,2.,1.14,bark)
  b.add(q)
  town.add(b,(x,-z,y-.53),factor,a)
  occupied.append((x,z,24))
  placed.append([x,z])
  if len(placed)>=(4 if n in (1,14,35,40,43,50,55,59) else 3):break
 if n in (7,11,14,19,23,28,32,34,35,36,37,40,43,50,54,55):
  ice=n in (23,35,43,50,54)
  for i in range(6900):
   x,z=R(13,1187),R(23,697)
   r=dist(x,z)
   if not 4.9<r<14:continue
   if any(hypot(x-u,z-v)<radius*.63 for (u,v),radius in exclusions[:8]):continue
   a=R(0,tau)
   k=R(1.6,4.)
   if ice:
    shade=mix(silver,t,R(0,.48))
    shards.slab([(x+cos(a+tau*j/5)*k,-z+.7*sin(a+tau*j/5)*k) for j in range(5)],-.8,R(.7,1.94),shade)
   elif n in (14,40) and r<8.:
    for j in range(4):
     pt=X(x,-z,-1.2)
     dst=pt+flat(4.,a+j*pi*.5,2.3)
     tip=pt+flat(1.6,a+j*pi*.5+.37,2.7)
     shards.face([pt+X(0,0,3),dst,tip],mix(L,t,R(.02,.6)))
   elif n in (7,36):
    for j in range(3):
     pt=X(x,-z,-.7)
     p=pt+flat(3,a+tau*j/3,1.7);v=flat(1.4,a+tau*j/3+pi*.5)
     shards.face([pt+X(0,0,1),p-v,p+v],mix(t,L,.67))
   else:
    shards.stone(x,-z,-.3,k,R(1.2,3.6),mix(c,t,R(.26,.68)),n=5)
   if len(shards.v)>4080:break
 rnd.setstate(state)
 return town,shards,dict(style=role,sites=placed)
