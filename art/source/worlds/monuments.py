# SPDX-License-Identifier: GPL-3.0-or-later
"""A landmark for each chart, with independent local rotor geometry when useful."""
from groves import *
def foot(b,r,c=onyx,d=gold,h=8):
 b.column((0,0,0),[(-12,r),(h*.16,r),(h*.36,r*.95),(h*.53,r),(h*.69,r),(h,r*.87)],[c,tilt(c,1.4),d,c,tilt(c,1.5)],12,dapple=True)
def fence(b,r,h,c=gold,n=10):
 for j in range(n):
  a=tau*j/n
  b.bar(flat(r,a,h-6),flat(r,a,h+1),.88,wood,5)
  b.bar(flat(r,a,h),flat(r,a+tau/n,h),.68,c,5)
def truss(b,r,h,c=plank,d=onyx):
 for j in range(4):
  k=tau*j/4+pi/4
  b.bar(flat(r,k,0),flat(.63*r,k,h),1.7,d)
  for i in range(2):
   u=1.-.185*i;a=flat(r*u,k,h*.5*i);v=flat(r*(u-.185),k+pi/2,h*.5*(i+1))
   b.bar(a,v,1.06,c,5)
   b.bar(a,flat(r*u,k+pi/2,h*.5*i),1.14,d,5)
   b.bar(flat(r*u,k+pi/2,h*.5*i),flat(r*(u-.185),k,h*.5*(i+1)),.76,c,5)
def pavilion(b,w,h,c=red,roof=fir,n=1):
 for j in range(n):
  scale=1-j*.19;ww=w*scale;bottom=j*h*.83
  b.box(0,0,bottom+2,ww*.71,ww*.62,h*.7,c,bevel=1)
  for u in (-1,1):
   for v in (-1,1):
    b.bar((ww*.32*u,ww*.27*v,bottom+1),(ww*.32*u,ww*.27*v,bottom+h*.67),1.2,bark)
   for i in range(-2,3):b.box(i*ww*.112,u*ww*.319,bottom+h*.25,ww*.069,.87,h*.24,wheat)
  # Concave, ridged tiled eaves with lifted corners.
  for i in range(4):
   def tile(x,z):
    t=(x-2)/4.;k=1.-z*.31
    return Matrix.Rotation(i*pi/2,3,'Z')@X(t*ww*k,-ww*.5*k,bottom+h*(.57+.12*z*z)+abs(t)**2*12*k)
   for x in range(4):
    for z in range(2):
     b.face([tile(x,z),tile(x+1,z),tile(x+1,z+1),tile(x,z+1)],tilt(roof,.92+z*.24))
    b.bar(tile(x,0),tile(x+1,0),1.,gold)
    b.line([tile(x,u) for u in range(3)],.52,tilt(roof,1.5),4)
  b.box(0,0,bottom+h,ww*.41,ww*.41,1.6,roof)
 b.column((0,0,h+(n-1)*h*.83),[(0,4),(2,4),(5,2),(11,.3)],[gold,plank,trimcolor],6)
def boat(b,c,trim,wreck=False):
 # Clinker-built hull with strakes, forward rails, stern lanterns, folded sails.
 for j in range(4):
  z=2+j*3.1
  p=[(-38+j,0),(-31,-8-j*.87),(16,-11-j*.63),(30,-6-j*.61),(40+j,1),(28,9+j*.36),(8,12+j*.5),(-31,10+j*.5)]
  b.slab(p,z-3.5,z,one([wood,plank]) if j!=3 else hide)
  if j==3:
   for a,v in zip(p,p[1:]+p[:1]):b.bar((*a,z+.55),(*v,z+.55),1.,gold,5)
 for x in range(-28,26,4):b.box(x,0,11.34,.32,15,.33,wood)
 for k in (-1,1):
  for x in (-24,-13,-2,9,20):b.column((x,k*12.6,6),[(0,1.4),(2,1.4),(3,1.06)],[brass,onyx],6,axis=(0,k,0))
 b.box(-23,0,11.5,14,16,7,c)
 b.box(-23,0,18.5,16,18,1.65,plank)
 for y in (-8,8):b.lamp(-28,y,17,.56)
 b.bar((26,0,9),(50,0,17),1.3,wood)
 for m,x in enumerate((-8,17)):
  tall=51-m*11
  tip=X(x+(14 if wreck else 0),5 if wreck else 0,tall)
  b.bar((x,0,11),tip,1.6,bark,7)
  for y in (-11,11):
   b.bar(tip,(x-8,y,12),.39,paper,4)
   b.bar(tip,(x+13,y,12),.38,wood,4)
  for j in (0,1):
   wide=11 if j==0 else 9
   p=tip-X(0,0,7+j*13)
   b.bar(p-X(2,wide+2),p+X(2,wide+2),.84,wood,6)
   if wreck and m==1 and j==0:continue
   def sail(u,v):
    return p+X(1.9*u+5.*sin(v*pi/3),wide*u,-3.82*v+u*u*.91-abs(u)*1.81*(wreck and v==3))
   for l in range(5):
    for k in range(3):
     if wreck and (l+j+k)%7==5:continue
     a=-1.+l*.4
     b.face([sail(a,k),sail(a+.4,k),sail(a+.4,k+1),sail(a,k+1)],(c if l in (1,2) and m==0 else paper) if k!=2 else trim)
  b.flag(tip.x,tip.y,tip.z-7,red,13,10)
def spire(b,c,t,accent,r=14,h=52):
 b.column((0,0,0),[(-8,r*1.28),(9,r),(11,r*1.05),(14,r*1.08),(.64*h,.69*r),(.67*h,.93*r),(.8*h,.87*r),(.82*h,r),(h,1.2)],[c,t,c,tilt(c,1.11),t,accent,t,c],10,dapple=True)
 fence(b,r*.93,h*.75,t,10)
 for i in range(6):
  b.bar(flat(r*.81,i*tau/6,h*.64),flat(r*.81,i*tau/6,h*.83),.83,onyx)
def spiral(b,o,rad,h,c,n=32):
 for j in range(n):
  k=j/(n-1);a=k*tau*1.95
  scale=.15+.84*k
  b.box(o[0]+cos(a)*rad*scale,o[1]+sin(a)*rad*scale,o[2]+k*h,5+10*k,4+7*k,5+6*k,tilt(c,R(.74,1.08)),a,.71)
def arch(b,w,h,r,c,t,material=0):
 for sign in (-1,1):
  p=(sign*w,0,0)
  b.column(p,[(-7,r*1.4),(2,r*1.3),(5,r),(h,r*.8),(h+2,r)],[c,t,c,t],7)
  b.bar((sign*w,0,2),(sign*(w+10),5,h*.66),r*.64,c,5)
 for j in range(11):
  a=pi*j/11;d=pi*(j+1)/11
  p=X(w*cos(a),0,h+sin(a)*w);q=X(w*cos(d),0,h+sin(d)*w)
  b.bar(p,q,r*R(.85,1.14),t if j==5 else tilt(c,R(.8,1.27)),6)
  if j%3==0 and material:b.stone(p.x,-1,p.z+2,r,r,t)
def great_tree(b,c,L,strangle=False):
 b.column((0,0,0),[(-8,17),(3,17),(19,11),(26,10),(38,13)],[wood,c,plank,c],10,dapple=True)
 for j in range(10):
  a=tau*j/10
  y=R(28,43)
  b.line([flat(7,a,18),flat(17,a+.15,10),flat(24,a,4),flat(y,a+.33,-3)],5,c,6,.76)
  k=R(16,34)
  front_tree=sin(a)<-.53
  if front_tree:k*=.59
  top=flat(k,a,35+R(-4,17)+(12.5 if front_tree else 0))
  b.line([flat(3,a,24),flat(k*.61,a-.14,35),top],4.5,wood,6,2.1)
  b.stone(top.x,top.y,top.z,R(10,20)*(.66 if front_tree else 1.),16,tilt(L,R(.66,1.23)),n=7)
  if strangle:
   b.line([flat(k,a,top.z),flat(k,a+.2,19),flat(11,a+.45,5),flat(8,a+1,-1)],1.36,mix(L,wood,.23),5,.71)
 b.stone(0,0,51,17,17,tilt(L,1.15),n=9)
def crystal_circle(b,c,t,L,n,variant):
 for j in range(n):
  a=tau*j/n;k=j%3
  h=(47 if variant!='flower' else 35)+R(-9,14)
  s=22 if variant=='flower' else (12 if variant=='claw' else 7)
  base=flat(13 if variant!='claw' else 26,a,-6)
  bend=flat(s if variant!='claw' else -17,a)
  b.shard(base,7+R(1,6),h,one([L,c,t]),bend.x,bend.y,n=5)
  b.shard(flat(24,a+.2,-6),6,15+R(3,17),mix(c,t,.64),bend.x*.41,bend.y*.41)
def gears(b,y,rad,c,axis=front):
 b.spoke(y,rad,8,0,axis)
 for j in range(10):
  a=tau*j/10
  p=X(y[0]+cos(a)*rad,y[1],y[2]+sin(a)*rad)
  b.bar(p,p+X(cos(a)*rad*.21,0,sin(a)*rad*.21),1.69,c,4)
def monument(row):
 global trimcolor
 n=row['id'];f,e,c,t,L,trim=palette(row)
 trimcolor=trim
 b=B();rotor=B();pivot=(0.,0.,0.);axis=0
 if n==1:
  foot(b,27,bark);truss(b,19,39)
  b.column((0,0,36),[(0,15),(3,16),(5,14),(7,9),(9,4),(18,3)],[fir,gold,fir,bronze,onyx],10)
  fence(b,14,45)
  pivot=(0,0,56);axis=1
  rotor.column((0,0,-3),[(0,4),(8,4),(12,.5)],[brass,gold])
  for j in range(4):
   a=tau*j/4+.18
   rotor.bar((0,0,0),flat(25,a),1.14,brass)
   rotor.column(flat(25,a),[(-5,1),(-2,4),(2,5),(4,5)],[wood,red,gold],8,axis=(-sin(a),cos(a),0))
  for i in [-1,1]:b.flag(i*26,-4,2,red,32,17,i)
 elif n==3:
  foot(b,33,slate,brass)
  b.column((0,0,0),[(3,20),(17,21),(27,18),(32,16),(53,12),(55,14),(62,14),(63,12)],[ink,bark,brass,slate,bark,onyx,amber],11,dapple=True)
  for j in range(8):
   a=tau*j/8
   b.line([flat(27,a,5),flat(22,a,25),flat(14,a,47)],2.,brass)
   b.shard(flat(11,a,49),3.,R(15,28),amber)
   b.bar(flat(20,a,13),flat(18,a,27),2.5,L)
  b.loop((0,0,20),20,2.3,onyx);b.loop((0,0,34),17,1.7,brass)
  pivot=(0,-22,22);axis=2;gears(rotor,(0,0,0),9,gold)
 elif n in (4,56):
  great_tree(b,c,L,n==56)
  if n==4:
   fence(b,14,25,paper);b.lamp(0,-17,14,.67,sky)
  else:
   for j in range(3):b.loop((j*6-6,-18,24+j*6),10,1.16,L,(.5,-1,.26),part=.86)
 elif n==5:
  crystal_circle(b,c,t,L,10,'claw')
  b.stone(0,0,12,14,19,mix(t,ivory,.6),d=1,n=8)
  pivot=(0,0,32);axis=1
  rotor.loop((0,0,0),17,1.06,sky,(.56,.58,1))
 elif n==6:
  for v in (-1,1):
   w=B();arch(w,13,19,5,c,t,1);b.add(w,(16*v,0,0))
  b.box(0,0,32,74,15,5,t,bevel=1)
  b.box(0,0,37,72,10,.68,blue)
  for y in (-7,7):b.box(0,y,36.6,74,3,3,c)
  b.flag(29,-6,39,trim,20)
  pivot=(0,-9,17);axis=2;rotor.spoke((0,0,0),15,9,1)
 elif n in (7,22,38):
  for i in range(10):
   for s in [-1,1]:
    b.bar((-22+i*5,s*13,-7),(-22+i*5,s*13,13),1.76,wood)
   b.box(-22+i*5,0,10,4.8,33.,2.22,tilt(hide,R(.71,1.12)))
  for i in [-1,1]:
   hut=B();localhouse(hut,fir if n==7 else one([trim,malachite,red]),wood,n!=22)
   b.add(hut,(i*13,i*4,12),1.09 if n!=38 else .81,a=i*.21)
  if n==7:
   q=B();palm(q,L,41);b.add(q,(15,19,1))
   b.flag(-17,10,18,red,29)
  elif n==22:
   for x in [-15,15]:
    for i in range(6):b.bar((x+i*2,-29,3),(x+i*2,-10,3),1.1,bark)
   b.flag(-9,-10,12,paper,30)
  else:
   for k in range(6):b.lamp(cos(k*pi/3)*28,sin(k*pi/3)*20,1,1.45 if k%2 else 2.14,trim)
   b.bar((0,0,1),(1,0,59),2.1,bark);b.lamp(1,0,49,1.3,gold)
 elif n in (8,51):
  arch(b,23,23,8,c,t,1)
  if n==8:
   for x in (-24,24):b.lamp(x,-6,24,1.1)
   b.loop((0,0,23),20.,2.3,trim,front)
  else:
   q=B();arch(q,13,10,7,c,t,1);b.add(q,(20,-16,-1),.77,-1.2);b.add(q,(-19,17,0),.93,.78)
   b.flag(0,-3,50,sky,20,13)
 elif n==9:
  foot(b,22,slate);truss(b,19,30,wood,slate)
  b.box(0,0,29,33,29,3,plank,bevel=.76)
  w=B();localhouse(w,fir,paper);b.add(w,(0,0,32),1.3)
  b.flag(11,0,46,red,24,14)
  for i in range(5):b.bar((-19+i,-13-2*i,28-i*6),(-11+i,-13-2*i,28-i*6),1.1,hide)
 elif n in (10,17,37):
  foot(b,27,slate)
  if n==10:
   q=B();localhouse(q,malachite,wood);b.add(q,(4,5,8),1.55)
   for j in range(6):
    y=j%3;z=j//3
    b.bar((-31,-18+y*6,11+z*6),(0,-18+y*6,11+z*6),2.9,hide)
  elif n==17:
   w=B();pavilion(w,28,19,wood,fir);b.add(w,(7,5,6))
   for j in range(3):b.lamp(26,10-j*10,0,.86)
  else:
   spire(b,c,t,trim,14,51)
   b.loop((0,0,37),20,1.63,trim)
  pivot=(14 if n!=37 else 0,-16,21 if n!=37 else 26);axis=2
  rotor.spoke((0,0,0),16 if n!=37 else 21,10,1 if n!=37 else 2)
 elif n==11:
  for k in [-1,1]:
   b.box(k*22,0,-4,11,24,36,slate,bevel=2)
   b.box(k*22,0,32,14,27,4,t,bevel=.86)
   b.lamp(k*22,-7,36,.72)
  for i in range(8):b.box(-16+4.5*i,0,4,3.8,6,25,tilt(wood,R(.9,1.26)))
  b.bar((-24,0,30),(24,0,30),3.1,brass)
  pivot=(0,-7,28);axis=2;rotor.spoke((0,0,0),11,8,0)
 elif n==12:
  mushroom(b,L,54)
  for j in range(7):
   w=B();mushroom(w,one([L,trim,t]),R(14,32));b.add(w,flat(R(22,31),tau*j/7))
  pivot=(0,0,55);axis=1
  for j in range(7):rotor.shard(flat(18,j*tau/7,4*sin(j)),1.1,3.6,sky)
 elif n in (13,57):
  foot(b,27,onyx if n==57 else c,trim)
  b.column((0,0,8),[(0,13),(6,10),(8,7),(19,4),(22,8)],[brass,fir,gold,onyx],12)
  pivot=(0,0,38);axis=1
  for j in range(3 if n==13 else 5):
   u=(cos(j*2.),sin(j*2.),.32+j*.27)
   rotor.loop((0,0,0),15+j*4.,1.3,gold if j%2==0 else trim,u,n=28)
   v=Vector(u).orthogonal().normalized()*(15+j*4)
   rotor.stone(v.x,v.y,v.z,3.,4.,one([gold,sky,red]),d=1)
  rotor.stone(0,0,-4,9.,13.,gold if n==13 else L,d=1,n=10,noise=.045)
  if n==57:spiral(b,(0,0,0),35,14,t,24)
 elif n==14:
  for i in range(11):
   a=pi*i/10
   b.column((0,4,3),[(0,2.3),(24,7),(37,5.7),(40,.63)],[L,tilt(t,R(.9,1.28)),paper],7,axis=(cos(a),.34,sin(a)))
  b.stone(0,-7,5,15,24,mix(silver,t,.38),d=1,n=12,noise=.04)
  b.loop((0,-7,11),15,1.42,trim,(.28,-.28,1.))
 elif n in (15,29,33,48,58):
  crystal_circle(b,c,t,L,9,'flower' if n==33 else ('claw' if n==48 else 'tower'))
  if n==15:
   b.shard((0,0,0),17,76,ink,9,-4,n=7)
   b.loop((0,0,45),19,1.6,trim,(.53,-.29,1))
  elif n==29:
   truss(b,27,49);pivot=(0,-26,35);axis=2;gears(rotor,(0,0,0),11,brass)
   for i in (-1,1):b.bar((i*18,-19,39),(0,-28,36),1.53,wood)
  elif n==33:
   for i in range(7):
    v=flat(37,i*tau/7);b.shard((0,0,5),7,16,paper,v.x,v.y,n=6)
  elif n==48:
   for i in range(7):b.column((-24+i*8,-19,-1),[(0,3.7),(52-i*4,3.6),(54-i*4,4),(55-i*4,4)],[c,L,trim],8)
  else:
   pivot=(0,0,41);axis=1
   for s in (-1,1):rotor.loop((0,0,0),24,2.3,L if s==1 else trim,(s,.74,.21),n=24,m=6)
   rotor.column((0,0,-17),[(0,.3),(17,10),(34,.3)],[mix(c,sky,.37),trim],6)
 elif n==16:
  for j in range(7):
   u=flat(24,j*tau/7)
   b.column(u,[(-6,5),(15,6),(16,7),(22,5),(26,4)],[wood,ivory,plank,t],7)
  b.bar((0,0,-5),(0,0,40),6.,wood)
  pivot=(0,-7,33);axis=2
  rotor.spoke((0,0,0),21,12,2)
 elif n==18:
  b.column((0,0,0),[(-12,13),(6,17),(15,12),(23,16)],[c,t,c],9)
  for k in range(3):
   q=B();q.bar((0,0,0),(27,0,8),3.3,plank)
   q.slab([(16,-4),(26,-4),(26,-10),(38,0),(26,10),(26,4),(16,4)],7,11,trim)
   b.add(q,(0,0,19),a=tau*k/3+.23)
  b.flag(0,0,15,red,37,19)
 elif n==19:
  q=B();localhouse(q,red,ivory);b.add(q,(-9,5,3),1.8)
  spire(b,ivory,fir,trim,10,48)
  b.bar((0,0,46),(0,0,63),1.25,gold);b.bar((-5,0,57),(5,0,57),1.04,gold)
 elif n in (20,21):
  foot(b,27 if n==20 else 21,bark)
  if n==20:
   pavilion(b,43,22,red,fir,2)
   for v in (-1,1):
    q=B();canopy(q,L,33);b.add(q,(v*29,6,0))
  else:
   for u in (-21,21):
    b.column((u,0,0),[(-8,6),(5,6),(7,4),(47,3.5),(49,5)],[bark,trim,red,bark])
    b.lamp(u,-4,22,.91)
   for j in range(3):
    b.box(0,0,36+j*5,57+j*5,6.,4,red if j==0 else fir)
   for m in (-1,1):b.bar((m*24,0,47),(m*36,0,51),1.93,gold)
   b.box(0,-4,33,11,2,14,brass,bevel=.56)
   b.column((0,-5,40),[(0,3),(1,3)],gold,4,axis=front)
 elif n==23:
  arch(b,21,19,7,c,silver)
  b.box(0,0,40,64,14,5,silver,bevel=1.3)
  for v in (-1,1):
   b.flag(v*22,1,44,red,19,10,v)
   for j in range(5):b.shard((v*24,R(-14,14),0),5,R(14,29),L,v*8,1)
 elif n==24:
  truss(b,25,49,plank,slate)
  for i in range(4):b.box(0,-11+i*7,43,33,6.5,3.5,plank)
  b.bar((-31,0,54),(30,0,54),3.,onyx)
  for i in (-1,1):
   b.line([(i*23,0,2),(i*26,0,53),(0,0,61)],1.56,wood)
  b.flag(-19,1,53,red,18)
  pivot=(0,-15,51);axis=2;rotor.spoke((0,0,0),13,8,0)
 elif n==25:
  arch(b,20,24,9,c,t)
  for j in range(8):
   a=j*tau/8;k=flat(26,a)
   b.column(k,[(-9,7),(21,6),(27,7),(46 if j%2 else 28,.3)],[c,t,t],6)
  for j in range(5):b.column((-11+j*5,0,40),[(0,3.8),(R(7,20),.22)],t,6,axis=(0,0,-1))
 elif n in (26,53):
  count=13 if n==53 else 8
  for j in range(count):
   a=tau*j/count;h=R(26,44)
   b.column(flat(25,a),[(-7,13),(h*.35,11),(h*.91,8),(h,7)], [c,mix(c,t,.35),t],6,axis=(-.22*cos(a),-.22*sin(a),1))
  b.column((0,0,21),[(0,17),(5,18),(10,16)],[tilt(L,.81),L],12)
  if n==26:
   b.line([(-30,0,0),(-30,-20,36),(0,-24,42),(0,0,44)],3,brass,8)
   pivot=(-30,-24,35);axis=2;rotor.spoke((0,0,0),10,8,0)
  else:
   for j in range(9):b.shard(flat(9,tau*j/9,23),4,R(12,27),L,2,4)
 elif n in (27,52):
  foot(b,20,c,t)
  truss(b,19,54,wood,bark)
  b.bar((0,0,31),(0,0,65),2.,brass)
  if n==27:
   b.flag(0,0,32,red,34,26)
   for v in [-1,1]:
    s=v*26
    b.bar((0,0,49),(s,2,30),1.88,plank)
    b.bar((0,0,16),(s,2,30),1.04,gold)
    b.face([(0,0,17),(s,2,30),(0,0,49)],paper if v<0 else amber)
  else:
   b.column((0,0,51),[(0,11),(4,11),(5,8),(12,7)],[red,brass,wood])
   pivot=(0,0,51);axis=1
   for i in range(6):
    a=tau*i/6
    rotor.bar((0,0,0),flat(31,a),1.1,gold)
    rotor.face([flat(13,a,-8),flat(32,a,-11),flat(30,a+.5,13),flat(12,a+.25,11)],red if i%2 else paper)
 elif n==28:
  foot(b,32,c,t)
  for k in range(8):
   a=k*tau/8
   b.column(flat(24,a),[(5,5),(10,5),(12,3),(32,3),(35,5),(36,5)],[c,t,paper,c,t],9)
   b.bar(flat(24,a,36),flat(24,a+pi/4,36),3.,t,5)
  b.column((0,0,0),[(7,19),(10,19),(12,17),(13,14)],[t,paper,sky])
  b.lamp(0,0,14,1.3,trim)
 elif n==30:
  for i in range(6):
   b.column(flat(18,tau*i/6),[(0,10),(i*3+9,10),(i*3+10,9)],[wood,gold],6,pi/6)
  b.column((0,0,0),[(-3,9),(18,11),(25,17),(30,17),(40,16),(47,10),(50,5)],[c,gold,brass,gold,hide,gold],10)
  b.column((0,-16,31),[(0,4),(1,4)],ink,9,axis=front)
  for i in range(5):
   w=B();bush(w,L,True);b.add(w,flat(28,tau*i/5),1.4)
 elif n==31:
  foot(b,31,c,t)
  for i in range(3):
   b.column(flat(17,tau*i/3),[(3,11),(8,10),(15,11),(18,7),(20,7),(22,8)],[c,plank,t,c,paper],10)
  b.column((0,0,0),[(4,9),(8,10),(23,16),(33,15),(43,7),(47,7),(49,10),(50,10)],[bark,plank,amber,t,plank,fir,wheat],12)
  for k in [-1,1]:b.loop((k*13,0,34),7,1.55,wood,front)
 elif n==32:
  arch(b,23,8,11,c,t,1)
  for s in (-1,1):
   b.lamp(23*s,-7,13,1.3)
   w=B();palm(w,L,30);b.add(w,(26*s,9,9))
  b.flag(0,2,38,red,19,11)
 elif n==34:
  for j in range(7):
   r=23-j*2.6
   b.stone(R(-4,4),R(-2,2),j*7.3,r,9.,mix(c,t,.22+j*.09),n=8,yaw=j)
  b.flag(0,0,46,red,28,14)
  for j in range(6):b.lamp(cos(j*tau/6)*24,sin(j*tau/6)*24,0,.52,trim)
 elif n==54:
  # Frost pines rising out of twin hexagonal salt beds.
  b.column((0,0,0),[(-11,32),(3,32),(5,31),(6,26),(11,24)],[c,L,silver,t],6,dapple=True)
  for j in range(6):
   a=tau*j/6
   b.shard(flat(25,a,2),6,22+7*sin(2*a),mix(L,t,.42),5*cos(a),5*sin(a))
  q=B();pine(q,fir,62,True);b.add(q,(-5,1,8))
  q=B();pine(q,L,42,True);b.add(q,(14,-6,8))
  b.lamp(-13,-19,5,.9)
 elif n in (35,50,55):
  q=B();boat(q,red if n==55 else fir,trim,n==55)
  if n==55:
   b.add(q,(0,0,2),1.04,-.24,Matrix.Rotation(.22,3,'X'))
   b.loop((27,-24,8),6,1.31,slate,front)
   b.line([(26,-22,10),(12,-23,5),(-13,-28,3)],1.54,brass,6)
   b.flag(-32,0,25,ink,29,16)
  else:
   b.add(q,(0,0,2),.73,.24)
   for u in range(10):b.box(-27+u*6,-18,-1,5.8,8.,6.,plank)
   if n==50:
    truss(b,14,42,wood,fir)
    b.bar((-14,0,42),(34,-4,44),2.,gold)
    b.bar((33,-4,44),(33,-4,18),.86,bark)
   else:b.flag(-24,-18,5,red,31,18)
 elif n==36:
  foot(b,23,c,t)
  b.column((0,0,3),[(0,19),(19,16),(21,16),(41,11),(43,12),(55,1)], [ivory,fir,paper,plank,red],10)
  fence(b,18,24,plank)
  pivot=(0,-18,36);axis=2;rotor.spoke((0,0,0),29,5,2)
 elif n==39:
  foot(b,24,t,c);spire(b,paper,trim,gold,14,63)
  b.column((0,0,49),[(0,12),(6,13),(11,10),(15,6),(20,1)],[malachite,fir,lake,gold],12)
  b.loop((0,0,72),4,.9,gold,front,part=.76)
  for j in [-1,1]:
   p=B();palm(p,L,39);b.add(p,(j*26,1,-4))
 elif n==40:
  for j in range(9):
   p=B();coral(p,one([L,t,amber]),R(23,39));b.add(p,flat(18,j*tau/9),.94)
  for j in range(9):
   a=(j-4)*.25
   v=X(42*sin(a),6,49*cos(a))
   b.line([(0,2,3),v*.55,v],2.7,L,6,1.06)
   b.bar(v,v+X(5,1,8),1.08,t,5)
   if j>0:b.bar(last,v,1.3,L,5)
   last=v
 elif n==41:
  foot(b,26,onyx)
  b.column((0,0,0),[(1,17),(8,17),(11,10),(47,10),(49,15),(51,16),(55,9)],[onyx,trim,c,brass,L,gold],12)
  for i in range(9):b.loop((0,0,11+i*3.7),13,1.45,brass if i%3 else L)
  for k in range(6):
   a=tau*k/6
   b.line([flat(25,a,5),flat(25,a,29),flat(13,a,39)],2,L,6)
   b.lamp(cos(a)*25,sin(a)*25,26,.57,trim)
  pivot=(0,0,60);axis=1
  rotor.shard((0,0,-6),6,24,trim);rotor.loop((0,0,3),12,1.1,trim,(.9,.1,.71))
 elif n in (42,59):
  foot(b,29,c,t)
  for u in (-1,1):
   for v in (-1,1):
    b.column((u*19,v*14,0),[(0,10),(25,9),(27,11),(30,11),(33,10)],[c,t,c,t],8)
    for k in range(5):
     a=tau*k/5
     b.box(u*19+cos(a)*8,v*14+sin(a)*8,33,4.5,3.4,4,c,a)
   b.box(0,u*14,4,33,5,20,mix(c,t,.63),bevel=.82)
   b.lamp(u*11,-18,12,.7)
  b.box(0,-17,4,13,1.14,14,ink)
  for i in range(6):b.box(-5+i*2,-18,4,1,.82,14,brass)
  if n==59:
   q=B();pavilion(q,33,18,red,ink,2);b.add(q,(0,0,21))
   for j in (-1,1):b.flag(j*21,-13,25,red,26,13,j)
  else:b.flag(-18,-13,29,trim,21)
 elif n==43:
  for j in range(12):
   v=flat(20,j*tau/12)
   b.shard(v,R(8,12),R(25,56),c,v.x*.64,v.y*.64)
  b.shard((0,0,-7),12,78,L,12,6,n=6)
  b.loop((6,0,53),10,1.75,trim,(.23,.51,1))
 elif n==44:
  foot(b,26,c,t)
  b.column((0,0,1),[(0,22),(11,20),(25,18),(32,13),(38,9),(51,6),(53,8)],[slate,bark,slate,wood,bark,amber],12,dapple=True)
  for j in range(5):
   a=tau*j/5
   b.bar(flat(17,a,13),flat(14,a,28),3.33,amber)
   q=B();snag(q,c,R(25,40));b.add(q,flat(30,a))
 elif n==45:
  for j in range(3):
   h=18+j*14;b.box(0,17*j-17,-3,40,16,h,c,bevel=2)
   b.box(0,17*j-17,h-3,42,18,3,t,bevel=.9)
  for s in (-1,1):b.bar((8*s,-30,0),(s*8,14,50),1.1,bark)
  for j in range(12):b.bar((-8,-30+3.8*j,4.33*j),(8,-30+3.8*j,4.33*j),.88,hide)
  b.flag(12,17,45,red,23,14)
 elif n==46:
  foot(b,26,c,t);fence(b,22,15,brass)
  b.column((0,0,2),[(2,17),(21,15),(22,17),(24,17),(33,13),(38,7),(39,1)],[onyx,gold,fir,lake,t,trim],12)
  pivot=(0,0,36);axis=1
  rotor.column((0,0,0),[(-4,3),(0,7),(8,11),(13,18),(15,18)],[fir,brass,silver,gold],12,axis=(.6,0,.8))
  rotor.bar((0,0,1),(15,0,23),1.2,onyx)
 elif n==47:
  foot(b,27,c,t)
  b.column((0,0,2),[(0,15),(10,15),(15,8),(34,8),(38,17),(42,17)],[onyx,brass,wood,gold,fir],10)
  for z in range(16,35,3):b.loop((0,0,z),10,1.25,hide)
  pivot=(0,0,43);axis=1;rotor.spoke((0,0,0),23,8,0,axis=up)
  for u in (-1,1):b.line([(0,0,24),(u*24,7,11),(u*39,-9,6)],1.48,hide,6)
 elif n==49:
  spiral(b,(0,0,0),34,13,t,33)
  for j in range(6):
   p=B();arch(p,18-j*1.3,15-j*1.8,2.86,t,ivory)
   b.add(p,(-19+7*j,-5,11),a=pi*.5)
  b.bar((-26,-5,31),(25,-5,27),2.33,hide)
 else:raise ValueError(row['landmark'])
 # Preserve the seed stream used by the map's mechanisms and treasure.
 from atelier import refine
 state=rnd.getstate()
 try:
  rnd.seed(218311+n*197)
  return refine(row,b,rotor,pivot,axis)
 finally:
  rnd.setstate(state)
bronze=brass
