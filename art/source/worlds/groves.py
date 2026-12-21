# SPDX-License-Identifier: GPL-3.0-or-later
"""Local ecosystems, shoreline scatter and small outposts."""
from sculpture import *
from mathutils.bvhtree import BVHTree
# Prune only individual pieces that cross a playable sightline. Keep the
# footing, seed and draw order identical. Ground is +X, -Y; +Z is up.
def sight_scale(row,piece,origin,yaw):
 x,y,z=origin
 near=[]
 for (u,v),radius in zip(row['points'][:8],(29,29,22,22,16,16,9,9)):
  if abs(x-u)>radius+54 or not (-radius-54<=-y-v<=185+radius):continue
  near.append((u,v,radius))
 if not near or not piece.v:return 1.
 rotate=Matrix.Rotation(yaw,3,'Z')
 local=[rotate@Vector(p) for p in piece.v]
 # Filter props far from projected gameplay locations before building a BVH.
 ext=max(hypot(p.x,p.y) for p in local)
 peak=max(p.z for p in local)+z
 near=[(u,v,r) for (u,v,r) in near if abs(x-u)<ext+r+2 and -ext-r-3<=-y-v<=peak+ext+r+3]
 if not near:return 1.
 samples=[]
 for u,v,r in near:
  for rad,count in [(0,1),(.65*r,12),(r,16),(r+1,24)]:
   for j in range(count):
    a=tau*j/count
    samples.append(Vector((u+cos(a)*rad,-v-sin(a)*rad,7.)))
 rays=[Vector((0,-cos(radians(a)),sin(radians(a)))) for a in (45,48,51,55,59,62)]
 loc=Vector(origin)
 for size in (1.,.89,.78,.67,.55,.44,.33):
  mesh=BVHTree.FromPolygons([loc+q*size for q in local],piece.f,all_triangles=False)
  if all(mesh.ray_cast(o,d,200.)[0] is None for o in samples for d in rays):break
 if size<1.:print('SIGHT',row['tag'],round(x),round(-y),size,'areas',near,flush=True)
 return size

def palm(b,c,h=29):
 b.line([(0,0,-6),(1,0,h*.31),(-1,2,h*.67),(1,3,h)],2.3,wood,5,1.3)
 for j in range(9):
  a=j*tau/9+R(-.08,.08);s=R(10,18)
  k=R(.5,1.15)
  o=X(1,3,h);v=flat(s,a);t=flat(3.4,a+pi*.5)
  a1=o+v*.56+X(z=k*7)
  c1=tilt(c,R(.69,1.14))
  for side in (-1,1):
   b.face([o,a1+t*side-X(z=2),a1][::side],c1)
   b.face([a1,a1+t*side-X(z=2),o+v-X(z=k*3)][::side],tilt(c1,.84))
 for i in range(3):b.stone(i-1,2,h-2,1.8,2,hide,n=4)
def pine(b,c,h=25,snow=False):
 b.bar((0,0,-6),(0,0,h*.79),h*.078,wood,5,h*.028)
 for i in range(3):
  k=h*(.30-i*.056)
  b.column((0,0,h*(.19+i*.21)),[(-1,k*.67),(0,k),(h*.406,.34)],[tilt(c,.47),tilt(c,.76+i*.14)],6,i*pi/6,dapple=True)
  if snow:b.column((0,0,h*(.24+i*.21)),[(0,k*.89),(h*.37,.31)],silver,6,i*pi/6)
def canopy(b,c,h=22,roots=False):
 b.bar((0,0,-8),(0,0,h*.66),h*.13,bark,6,h*.08)
 for i in range(4):
  a=pi*i*.5+R(-.4,.4);r=h*R(.16,.39)
  v=flat(r,a,h*R(.49,.86))
  b.bar((0,0,h*.37),v,1.62,wood,5,.88)
  if roots:b.line([X(z=h*.5),flat(h*.38,a,h*.32),flat(h*.54,a,-4)],1.8,wood,5,1.2)
  b.stone(v.x,v.y,v.z,h*R(.23,.41),h*.31,tilt(c,R(.66,1.24)),d=1,n=5,noise=.17)
 b.stone(0,0,h*.81,h*.34,h*.31,tilt(c,1.08),d=1,n=6)
def bush(b,c,heather=False):
 for k in range(4):
  x=R(-6.,6.);y=R(-6.,6.)
  b.stone(x,y,-.5,R(3.,6.),R(3.,9.),c if not heather else tilt(malachite,.8),n=4)
  if heather:b.stone(x+1,y,R(3,5),3.8,4.8,tilt(c,R(.77,1.14)),n=5)
def reed(b,c,h=18,bamboo=False):
 for i in range(5):
  x,y=R(-6,6),R(-6,6)
  z=h*R(.47,1.18)
  d=R(-3,1)
  a=X(x,y,-4);v=X(x+d,y,z)
  if bamboo:
   b.column(a,[(0,1.1),(.4*z,1.1),(.41*z,1.3),(.44*z,1.),(.7*z,1.),(.72*z,1.3),(.75*z,1.),(z,.88)],[c,hide,hide,c,hide,hide,c],5,axis=v-a)
   for k in range(3):
    u=flat(R(4,9),R(0,tau),R(2,6))
    b.face([v+u,v-X(1,1,3),v+X(1,1,-2)],tilt(c,R(.79,1.27)))
  else:
   b.bar(a,v,.55,c,4,.36)
   b.bar(v-X(0,0,2),v+X(0,0,2),.9,hide,4)
def cactus(b,c):
 h=R(18,32)
 b.column((0,0,-6),[(0,2.4),(h+2,2.4),(h+5.,1.7),(h+6,.24)],c,7,dapple=True)
 for k in [-1,1]:
  z=R(.35,.6)*h
  b.line([(0,0,z),(5.*k,0,z+1),(6*k,0,z+3),(6*k,0,z+8)],1.6,c,6,1.44)
  b.stone(6*k,0,z+8,1.85,1.9,amber,n=5)
def mushroom(b,c,h=24):
 b.column((0,0,-4),[(0,h*.23),(6,h*.118),(h*.78,h*.10),(h*.87,h*.28)],[mix(paper,c,.44),mix(silver,c,.29),gold],7)
 b.column((0,0,h*.74),[(-1,h*.32),(0,h*.48),(h*.11,h*.45),(h*.24,h*.27),(h*.32,h*.06)],[mix(c,sky,.42),ivory,c,tilt(c,1.08)],9,dapple=True)
 for j in range(5):b.column(flat(h*.26,j*tau/5,h*.953),[(0,1.67),(1.1,1.12)],wheat,5)
def coral(b,c,h=23):
 for j in range(5):
  a=tau*j/5
  v=flat(R(4,10),a,h*R(.44,.84))
  b.line([(0,0,-5),flat(4,a,h*.36),v,v+X(0,0,h*.23)],2.2,tilt(c,R(.84,1.14)),5,1.45)
  b.bar(v,v+flat(.23*h,a,h*.19),1.42,mix(c,paper,.18),5,1.1)
def snag(b,c,h=22):
 b.bar((0,0,-6),(1,-1,h),3.6,c,6,1.)
 for j in range(5):
  a=tau*j/5;v=flat(R(5.,10),a,h*R(.41,.83))
  b.line([(0,0,h*.36),v,v+X(z=R(4.,11))],1.7,tilt(c,1.14),5,.66)
def mesas(b,c,t,h,n=7,blade=False):
 r=h*R(.27,.63)
 levels=[(-h*.43,r),(.18*h,r*.87),(.21*h,r),(.30*h,r),(.34*h,r*.76),(.65*h,r*.66),(.68*h,r*.86),(.93*h,r*.77),(h,r*.65)]
 pal=[tilt(c,.82),c,mix(t,c,.29),c,mix(c,t,.37),c,mix(c,t,.58),t]
 b.column((0,0,0),levels,pal,n,R(0,1.4),axis=(.17,.13,1) if blade else up,dapple=True)
def fossil(b,c,h=26):
 for j in range(4):
  p=[(j*5.,1.-cos(.12+k*.26)*7,4+h*R(.6,1.)*sin(.12+k*.26)) for k in range(5)]
  b.line(p,1.85,c,5,1)
 b.bar((-3,0,1),(18,0,1),3.1,hide,6)
def localhouse(b,roof,paint=paper,gable=True):
 b.box(0,0,-9,22,16,11,slate)
 b.box(0,0,1.8,21,15,11,paint)
 for x in (-8.5,8.5):
  for y in (-7.6,7.6):b.box(x,y,1.6,1.6,1.6,11.6,bark)
 b.box(-3,-7.63,2,5,.63,8,ink)
 for x in (-7.2,4.25):
  b.box(x,-7.7,6,3,.5,3.6,amber)
  b.box(x,-8,5.72,4.7,1.,.65,wood)
 for x in (-10.52,10.52):b.box(x,0,6,1.,4,4.8,gold)
 if gable:
  for d in (-1,1):
   b.face([(-10,d*7.5,12.),(0,d*7.5,20.9),(10,d*7.5,12.)][::d],paint)
   b.face([(0,-10,21.),(d*13,-10,11.5),(d*13,10,11.5),(0,10,21.)][::d],roof)
   b.bar((0,-10,21),(d*13,-10,11.5),.8,paper,5)
   b.bar((d*13,-10,11.5),(d*13,10,11.5),.85,bark,5)
   for u in (-6,0,6):b.bar((0,u,21),(d*13,u,11.5),.34,tilt(roof,1.24),4)
  b.bar((0,-11,21),(0,11,21),1.,gold,5)
  b.box(6,5,14,3.,3.,7,bark)
 else:
  b.box(0,0,12,23,17,1.7,wood)
  for j in range(6):b.box((j-2.5)*3.9,0,13.6,3.81,17.,.82,roof if j%2==0 else paper)
  b.column((4,1,14),[(0,3.4),(5,3.7),(6,2.3)],plank,8)
def ruins(b,c,t,steps):
 for i in range(steps):
  z=i*5-5
  for j in range(3):
   b.box((j-1)*9+(i%2)*2,0,z,8.9,8,4.88,tilt(c,R(.73,1.23)),bevel=.46)
 for j in [-9,3,11]:
  if R(0,1)>.3:b.box(j,0,z+4.9,6,8.,5.55,t,bevel=.66)
def turbine(b,c):
 b.column((0,0,0),[(-7,6),(2,7),(4,6),(23,5),(24,8),(34,.2)],[slate,red,ivory,plank,c],8)
 b.spoke((0,-9,23),12,4,2)
def grow(b,n,c,t,L,h):
 if n in (4,7,20,38,56):
  canopy(b,L,h,n in (4,7,56))
 elif n in (10,23,46,54):pine(b,L,h*1.35,n!=10)
 elif n in (14,40):coral(b,L,h*.82)
 elif n in (1,6,24,42,45,51,52):
  from frontier import hoodoo
  hoodoo(b,c,t,h*1.26,R(.78,1.48))
 elif n in (3,5,15,25,26,29,33,35,43,48,50,53,58):
  for j in range(3 if n!=33 else 5):
   a=j*tau*.36
   k=1 if j==0 else R(.39,.85)
   ac=one([mix(c,t,.21),mix(t,c,.5),c])
   if n in (5,29,33,48,58):ac=one([mix(c,L,.74),mix(t,c,.4),c])
   u=h*R(.22,.43)
   b.shard((cos(a)*u,sin(a)*u,-5),h*k*.29+2.8,h*k*1.49,ac,cos(a)*u,sin(a)*u,one([4,5,6]),.74 if n!=3 else .22)
 elif n==12:mushroom(b,L,h)
 elif n==16:
  b.column((0,0,-6),[(0,6),(h*.45,7),(h*.5,7.7),(h*.57,7.5),(h+6,6.1),(h+6.6,4.9),(h+7,2.2)],[c,plank,t,c,t,bark,hide],8,axis=(.55,.34,1.))
 elif n in (17,22,36):reed(b,L,h*.67)
 elif n==21:reed(b,L,h*1.3,True)
 elif n in (8,9,13,19,27,31,34,37,47,57):
  if n in (8,37):mesas(b,c,t,h,6)
  else:b.stone(0,0,-3,h*.58,h*1.13,mix(c,t,.42),n=7,yaw=R(0,tau))
 elif n==30:bush(b,L,True)
 elif n==39:palm(b,L,h*1.2)
 elif n==44:snag(b,mix(c,t,.3),h*1.12)
 elif n==49:fossil(b,L,h*.68)
 elif n==55:
  for k in range(3):
   b.box(k*4,0,1.,3.67,R(12,22),2.4,one([wood,plank,hide]),R(-.25,.25))
  b.bar((0,0,-4),(-6,8,h*.67),1.6,wood)
 elif n==59:ruins(b,mix(c,t,.37),t,rnd.randint(3,6))
 elif n in (11,28,32,18):bush(b,L)
 else:b.stone(0,0,0,h*.56,h*.9,mix(c,t,.46),n=6)
def scatter(row,height,dist):
 f,e,c,t,L,trim=palette(row)
 n=row['id'];hero=row['points'][8]
 crown=B();rubble=B();camp=B()
 occupied=[];centres=[];dense=n in (4,7,10,20,21,22,30,38,44,56)
 for _ in range(230):
  x=R(-117,1317);z=R(-51,748)
  if not -116<dist(x,z)<-16 or hypot(x-hero[0],z-hero[1])<81:continue
  if any(hypot(x-a,z-b)<51 for a,b in centres):continue
  centres.append((x,z))
  for k in range(rnd.randint(3,5) if dense else rnd.randint(2,4)):
   u=x+R(-23,23);v=z+R(-21,21)
   inland=-dist(u,v)
   if inland<12 or hypot(u-hero[0],v-hero[1])<73 or any(hypot(u-a,v-z)<13 for a,z,_ in occupied):continue
   occupied.append((u,v,14))
   h=min(inland*1.5,R(19,41)*(1.23 if k==0 else .83))
   b=B()
   if k==2 and n in (1,6,18,24,27,42,45,51,52):cactus(b,malachite)
   else:grow(b,n,c,t,tilt(L,R(.78,1.13)),h)
   axis=R(0,tau) if n!=59 else one([0,pi/2])
   anchor=(u,-v,height(u,v)-1.7)
   crown.add(b,anchor,scale=sight_scale(row,b,anchor,axis),a=axis)
  if len(crown.v)>37500:break
 # Broken rubble and low growth ground the larger forms.
 for _ in range(2100):
  x=R(-114,1314);z=R(-45,773);d=dist(x,z)
  if hypot(x-hero[0],z-hero[1])<47:continue
  if -55<d<-6:
   b=B()
   if dense and rnd.random()<.36:
    b.stone(0,0,-1,R(4,8),R(5,12),tilt(L,R(.81,1.33)),n=5)
   else:b.stone(0,0,-1.6,R(2.7,8.2),R(4.,11.),mix(c,t,R(.23,.71)),n=5)
   rubble.add(b,(x,-z,height(x,z)),a=R(0,tau))
  elif 3<d<13:
   a=R(0,tau);r=R(1.,3.5)
   b=[(x+cos(a+tau*j/5)*r,-z+sin(a+tau*j/5)*r*.7) for j in range(5)]
   rubble.slab(b,-.4,R(.26,1.48),mix(c,t,R(.14,.77)))
  if len(rubble.v)>18400:break
 # Small settlements use the local roof, timber and cloth rather than team hues.
 homes=[]
 towns=12 if n==59 else (4 if not dense else 3)
 for _ in range(650):
  x=R(38,1162);z=R(35,685)
  if not -85<dist(x,z)<-21 or hypot(x-hero[0],z-hero[1])<112:continue
  if any(hypot(x-a,z-b)<139 for a,b in homes):continue
  if any(hypot(x-a,z-b)<34 for a,b,_ in occupied):continue
  occupied.append((x,z,32))
  homes.append((x,z))
  b=B()
  if n in (1,6,13,16,17,18,21,24,27,28,31,34,36,39,42,44,45,51,52,59):
   localhouse(b,one([fir,red,trim]),mix(t,paper,.56),n in (17,21,28,34,36))
   b.flag(-9,8,11.,one([red,trim,sky]),19,8)
  elif n in (3,5,8,11,15,19,25,26,29,33,35,37,41,43,46,48,50,53,54,57,58):
   b.column((0,0,0),[(-11,12),(3,12),(5,10),(6,10),(8,8),(20,7),(21,8),(24,7),(26,6),(29,7),(37,.4)],[onyx,c,trim,onyx,fir,brass,wheat,gold,c,trim],8)
   for j in range(4):
    a=tau*j/4
    b.bar(flat(11,a,0),flat(7,a,19),.92,gold,5)
  else:
   localhouse(b,mix(fir,trim,.4),wood)
   b.lamp(9,-8,2,.8)
  camp.add(b,(x,-z,height(x,z)-1),R(.88,1.3),R(-.42,.42))
  if len(homes)>=towns:break
 return crown,rubble,camp,occupied
