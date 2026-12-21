# SPDX-License-Identifier: GPL-3.0-or-later
"""Local coordinates at the bearing of each real sculpture."""
from mechanisms import *
def lagoon():
 b,w=B(),B()
 # Mooring chain, salt-stained sandstone, compass rose of teak and brass.
 b.column((0,0,0),[(-11,32),(2,32),(4,30),(5,31),(6,30),(7,28),(8,28)],[onyx,plank,brass,hide,brass,fir],24,dapple=True)
 b.loop((0,0,8),27.5,.76,wheat,n=32)
 for i in range(12):
  a=tau*i/12
  b.bar(flat(15,a,8),flat(25,a,8),.51,hide,4)
  b.column(flat(28,a,6),[(0,1.6),(3,1.6),(4,1),(4.3,.75)],[brass,gold,ivory],6)
  if i in (1,5,7,11):
   b.bar(flat(27,a,9),flat(14,a+.21,24),1.3,brass,5)
   b.lamp(*flat(26,a,8),.85,col('64e4cd'))
 for y in (-10,10):
  for sign in (-1,1):
   b.box(15*sign,y,9,7,6,4,wood,bevel=.75)
   b.bar((15*sign,y,10),(0,y,34),1.84,plank,6,1.61)
   b.bar((11*sign,y-.12,17),(0,y-.12,32.4),.69,gold,6)
   b.bar((15*sign,y,11),(12*sign,y,15.8),2.54,brass)
   b.bar((13.4*sign,y,14),(12.8*sign,y,15.2),2.56,wheat)
  b.bar((-6,y,25),(6,y,25),1.1,hide)
  b.bar((0,y-2,34),(0,y+2,34),4.2,onyx,12)
  b.bar((0,y-2.1,34),(0,y-1.6,34),3.1,gold,12)
 b.bar((0,14,34),(0,-14,34),1.1,brass,12)
 b.column((0,-14,34),[(0,2.3),(1,1.74),(2.8,.08)],[sky,ivory],8,axis=(0,-1,0))
 # Vertical paddle wheel with scoop-shaped enamel blades. The axle is local Y.
 for y in (-4.8,4.8):
  w.loop((0,y,0),20,1.28,gold,front,n=36)
  w.loop((0,y,0),17.8,.65,paper,front,n=36)
  w.loop((0,y,0),7.8,.92,brass,front,n=24)
  w.column((0,y+1.6,0),[(0,3.45),(.5,4.1),(2,4.1),(3,2.7)],[brass,fir,gold],10,axis=(0,-1,0))
 for j in range(12):
  a=j*tau/12
  local=B()
  for y in (-4.8,4.8):
   local.bar((3,y,0),(21.3,y,0),.82,hide if j%2 else gold,5)
   local.bar((19,y-1,0),(19,y+1,0),1.5,brass,6)
  local.box(21.35,0,-1.1,1.3,12.7,5.24,malachite if j%2 else lake,bevel=.28)
  local.box(22,0,1.36,2,13,1.12,ivory,bevel=.29)
  local.box(22.5,0,-2.89,2.12,12.88,.72,gold,bevel=.24)
  w.add(local,rotate=Matrix.Rotation(a,3,'Y'))
 # Two mast heads with split signal flags mark the windward side.
 for x in (-20,19):
  b.flag(x,12,8,col('ee5638') if x<0 else ivory,28,11)
  b.bar((x,12,13),(x,12,16),1.15,brass)
 return b,w,(0,0,34),2
def starfall():
 b,w=B(),B()
 slag=col('382e43');lava=col('ff632e')
 b.column(X(),[(-14,35),(0,35),(3,31),(6,31),(8,27),(9,24),(14,23),(15,26),(17,21)],[slag,steel,onyx,brass,red,slag,brass,lava],12,angle=pi/12,dapple=True)
 for i in range(6):
  a=i*tau/6
  q=B()
  q.box(26,0,6,11,9,12,slag,bevel=1)
  q.box(26,0,12,10.,8,3,gold,bevel=.65)
  q.column((26,0,13),[(0,5),(6,4.6),(7,4.7),(7.8,4.2),(16,3),(18,3.7),(19,3.4),(26,.6)],[brass,amber,gold,onyx,brass,lava,gold],6,dapple=True)
  q.bar((32,0,3),(32,0,11),.78,lava)
  q.line([(27,3,22),(24,7,17),(20,16,10)],1.21,brass)
  b.add(q,a=a)
 b.loop(X(0,0,18),19,1.5,gold,n=24)
 b.loop(X(0,0,19),16,1.5,paper,n=24)
 b.column(X(0,0,17),[(0,16),(.45,16),(2.7,10)],[lava,amber],16)
 b.bar((0,0,18),(0,0,52),1.1,amber)
 # The mineral sits on a physical spindle. Copper armatures turn with it.
 for j in range(3):
  a=tau*j/3
  axis=flat(.8,a,.41)
  w.loop(X(),18.6,.86,gold if j!=1 else copper(),axis,n=24)
  w.shard(flat(12,a,-4),3,9,lava,1,-1)
 for k in range(10):
  a=tau*k/10
  w.shard(flat(6,a,-6),3,11+6*(k%3==0),slag if k%3 else brass,cos(a)*3,sin(a)*3)
 w.shard((0,0,-11),8,25,lava,1,0,6)
 return b,w,(0,0,42),3
def copper():return col('cc7848')
def icewatch():
 b,w=B(),B()
 b.column(X(),[(-12,29),(1,28),(4,25),(6,24),(7,22)],[lake,blue,steel,ivory],14)
 b.column((0,0,7),[(0,13),(3,11),(11,10),(18,9),(26,8),(32,7),(33,12),(35,12),(36,10),(38,8),(47,8),(48,10),(51,8),(58,.5)],[onyx,ivory,red,ivory,red,slate,brass,fir,brass,wheat,onyx,red,amber],12)
 fence(b,11,35,gold,10)
 for i in range(8):
  a=tau*i/8
  b.bar(flat(8,a,38),flat(8,a,47),.68,fir)
  b.shard(flat(18,a,4),R(3,6),R(5,16),one([silver,sky,blue]),2.,-3.)
 # Glazed observation deck, tiedowns, reflector and hood above the roof.
 b.loop((0,0,7.2),23.2,.6,col('2e6485'),n=36)
 b.loop((0,0,7.36),21.8,.43,brass,n=36)
 b.loop((0,0,8.85),24.9,.57,steel,n=32)
 for j in range(16):
  a=tau*j/16.
  b.bar(flat(24.9,a,4.1),flat(24.9,a,8.85),.55,onyx,5)
  b.bar(flat(12.1,a,43.),flat(13.8,a,42.8),1.15,col('315273'),6)
  if j%2:
   b.column(flat(23.2,a,7.),[(0,1.4),(1.,1.6),(2.,1.25),(3.84,.55)],[fir,brass,wheat],6)
   b.bar(flat(4.1,a,61.21),flat(9.35,a,55.),.64,col('c62628'),5)
 b.column((0,0,60.),[(0,6.7),(1.,7.6),(2.,7.6),(2.67,6.34),(4.,6.)],[fir,brass,ink,brass],18)
 w.loop(X(),6.33,.88,gold,n=24)
 w.bar((-11,0,1),(12,0,1),1.76,brass,8)
 w.bar((-13.,0,1.),(-9.,0,1.),2.94,wood,8)
 w.bar((7.8,0,1),(12.8,0,1),3.4,gold,8)
 w.bar((12.8,0,1),(14.3,0,1),2.84,ivory,8)
 w.column(X(),[(0,5.64),(1.,5.53),(3.,4.42),(4.,3.32),(5.,1.74)],[red,amber,wheat,silver],12)
 for k in (-1,1):
  w.bar((10.,3.8*k,1.),(15.,3.8*k,1.),.76,brass)
 return b,w,(0,0,64.5),3
def feature(r,stage):
 i=r['key']
 if i==60:return lagoon()
 if i==61:return starfall()
 if i==2:return icewatch()
 b,w,o,axis=monument(stage)
 return b,w,o,1 if axis==1 else (3 if axis else 0)
def gear(r,stage):
 k=r['key']
 if k not in (60,61,2):return relic(stage)
 m=B()
 if k==60:
  m.column(X(),[(-4,11),(-1.4,13),(.7,13),(1.9,12)],[brass,gold,fir],16)
  m.loop(X(0,0,2),11,.66,wheat,n=18)
  for j in range(8):
   a=tau*j/8
   m.bar(flat(7,a,2.2),flat(10,a,2.2),.51,silver,4)
  m.slab([(-3,-1),(6,10),(3,1)],2.5,4,red)
  m.slab([(-3,-1),(-6,-10),(3,1)],2.5,4,ivory)
  m.bar((0,0,3),(0,0,5),1.68,gold)
 elif k==61:
  for sign in (-1,1):
   m.line([(sign*2,-12,2),(-sign*1,-3,2),(-sign*7,3,2),(-sign*4,9,2)],1.63,gold)
   m.bar((sign*2,-13,2),(sign*1.1,-7,2),2.3,wood)
  m.shard((0,5,0),4,8,amber)
 else:
  m.bar((0,10,0),(0,-9,0),2,sky)
  m.bar((-8,6,0),(8,6,0),1.6,brass)
  m.loop((0,12,0),3,1,gold,n=8)
  m.line([(-11,-2,0),(-7,-7,0),(0,-11,0),(7,-7,0),(11,-2,0)],2.2,silver)
  for x in (-9,9):m.shard((x,-4,-2),3.6,6,sky,0,4)
 return m
