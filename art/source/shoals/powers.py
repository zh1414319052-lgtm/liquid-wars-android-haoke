# SPDX-License-Identifier: GPL-3.0-or-later
"""The four powers saved for a tap. Their silhouettes also recur in the spells."""
from jeweller import *

def flare(b,p,r,m=white,n=4,a=0):
 with b.at(p,a,r):
  b.plate(star(1,.274,n),.02,.23,m,.042)
  b.pearl((0,0,.09),.239,m,9,5)

def glisten(b,p,r=1,a=-20,m=L('eeffff')):
 with b.at(p,a,r):
  b.blade([(0,-1.67,0,.025,.03),(0,-.25,0,.12,.07),(0,0,.09,.23,.105),(0,.28,0,.12,.07),(0,1.67,0,.026,.03)],m)
  b.blade([(-1.19,0,0,.02,.03),(-.18,0,.012,.136,.085),(0,0,.08,.21,.13),(.18,0,.012,.13,.085),(1.19,0,0,.02,.03)],m)
  b.pearl((0,0,.03),.24,m,9,6)
def icebranch(b,jewel=True):
 xs=[blueSteel,silver,lake,C('1bb1fa'),G('1fbeff'),G('ccf7ff'),C('53d5ff'),C('017de8')]
 def stem(path):b.blade(path,xs,sharp=1.26)
 stem([(1,0,.2,1.26,.6),(4,0,.54,.78,.88),(7.6,0,.79,.72,.91),(11.6,0,1.,.64,.8),(13.4,0,.99,.06,.26)])
 for sign in (1,-1):
  with b.at(scale=(1,sign,1)):
   stem([(5.0,.18,.57,.76,.62),(6.59,1.9,.75,.65,.78),(7.7,3.57,.98,.69,.64),(7.99,4.97,1.11,.045,.1)])
   stem([(8.8,.25,.99,.65,.49),(10.46,1.43,1.04,.48,.53),(11.01,2.94,.97,.08,.06)])
   if not jewel:
    stem([(4,.85,.29,.67,.43),(4.56,2.19,.4,.52,.4),(4.28,3.57,.72,.05,.1)])
    b.pearl((9.13,3.82,1),.42,G('9decfd'),9,5)
 b.blade([(10.15,0,.81,.05,.35),(12.32,0,1.13,1.46,1.01),(15.4,0,1.27,.05,.11)],
          [lake,arctic[2],blueSteel,arctic[3],arctic[4],snow,arctic[2],silver])
 if jewel:
  b.tube([(11.,-.97,.38),(12.62,-1.62,.69),(15.67,0,1.18),(12.62,1.62,.69),(11.,.97,.38)],.21,light,n=6)
 else:
  b.tube([(11.,-.97,.38),(12.62,-1.62,.69),(15.67,0,1.18),(12.62,1.62,.69),(11.,.97,.38)],.18,silver,n=6)
def snowflake(b,active=True):
 if active:
  b.spin((0,0,0),[(-3.98,7.),(-3.64,9.06),(-2.91,10.6),(-2.29,11.6),(-1.19,11.6),(-.68,10.9),(.13,10.15),(.26,9.92)],
         [blueSteel,brass,gold,rim,light,silver,blueSteel],n=48)
  b.ring((0,0,-1.11),11.35,.42,brass)
  b.ring((0,0,-.49),10.84,.51,light)
  b.disk((0,0,.05),9.78,.94,ink,.29,48)
  b.ring((0,0,.45),8.21,.18,G('0f75ff'))
  b.plate(regular(6,8.64),.71,.67,[blueSteel,C('2154bd'),silver,E('01449f')],.19)
  b.plate(star(8.8,.62,6,30),1.12,.42,[silver,M('85eaff'),M('85eaff'),ink],.13)
  for i in range(6):
   with b.at(a=i*60+30):
    b.plate([(6.8,0),(10.8,-2.61),(13.73,0),(10.8,2.61)],.28,1.94,[rim,gold,light,M('e98d19')],.42)
    b.plate([(8.04,0),(10.79,-1.85),(12.66,0),(10.79,1.85)],1.21,.71,[light,M('fca64b'),light,ink],.19)
    b.cut((10.61,0,1.75),1.45,deeps,8,1.4,0,.81)
    b.pearl((13.1,0,1.22),.45,light,8,5)
    for s in (-1,1):
     b.tube([(3.12,.07*s,1.62),(5.38,1.78*s,1.64),(8.65,.41*s,1.55)],.18,G('82e4ff'),6)
     for a in (14,21):b.pearl(polar(10.08,s*a,.19),.36,light,9,5)
  b.cut((0,0,-3.59),6.,deeps,12,-1.)
  b.ring((0,0,-3.89),6.28,.4,gold)
 for i in range(6):
  with b.at((0,0,1.82 if active else .0),a=i*60+30):icebranch(b,active)
  with b.at((0,0,2.75 if active else .6),a=i*60):
   if active:
    b.blade([(2.6,0,.1,.2,.4),(4.66,0,.54,1.08,.88),(6.7,0,.46,.045,.17)],[silver,arctic[2],deeps[3],silver,arctic[1],snow,arctic[4],arctic[3]])
   else:
    b.blade([(2,0,.12,.16,.22),(4.4,0,.11,1.06,.88),(7.8,0,.35,.06,.07)],arctic)
    flare(b,(11.3,0,.12),1.6,snow)
 z=3.22 if active else 1.
 b.disk((0,0,z),3.65,1.54,[brass,gold,light] if active else [blueSteel,silver,white],.26,n=6,a=30,polish=False)
 b.plate(regular(6,3.06,30),z+.79,.39,[silver,light,silver,ink],.135)
 b.cut((0,0,z+1.22),2.78,arctic if active else deeps,12,1.23)
 for i in range(6):b.pearl(polar(2.91,30+60*i,z+1.33),.36,light if active else silver,8,5)
 glisten(b,(-1.53,.87,z+2.59),1.03)
 glisten(b,(8.03,7.69,1.47),.67,-17)
 if active:
  for i in range(6):
   with b.at(a=i*60):
    b.plate([(8.16,0),(10.5,-1.43),(11.06,0),(10.5,1.43)],.65,.73,[silver,light,brass,gold],.16)
    b.cut((10.,0,1.07),.79,deeps,n=6,h=1.35)
  glisten(b,(-12.37,-.01,2.33),.82,-9)
 

def droplet(b,frame=True,c=jade):
 # A pear cut in three rows. Deepest tones on top simulate internal reflection.
 levels=[(-6.73,.14),(-6.16,2.49),(-4.23,4.61),(-1.83,5.15),(.7,4.67),(3.86,3.07),(7.47,1.04),(10.,.03)]
 path=[(w,y)for y,w in levels]+[(-w,y)for y,w in levels[::-1]]
 if frame:
  rail=loop([(x*1.092,y*1.052,.08)for x,y in path],4)
  b.tube(rail,.63,gold,10,closed=True)
  b.tube([(x*1.027,y*1.015,.44)for x,y,z in rail],.197,light,7,closed=True)
  b.plate(loop([(x*1.03,y*1.02)for x,y in path],2),-.56,.98,brass,.06,True)
 last=None;n=12
 for i,(y,w) in enumerate(levels):
  row=b.points([(cos(tau*(j+.5*(i%2))/n)*w,y,.24+sin(tau*(j+.5*(i%2))/n)*w*.71)for j in range(n)])
  if not last:b.face(row,c[4])
  else:
   for j in range(n):
    k=(j+1)%n
    tri=[(row[j],row[k],last[k]),(last[k],last[j],row[j])]if i%2 else [(row[j],row[k],last[j]),(last[k],last[j],row[k])]
    for v,ids in enumerate(tri):
     idx=(j*5+i*3+v*5)%8
     if 1<=i<=3:idx=[3,7,3,6,2,3,1,6][idx]
     if i>=5:idx=[4,1,0,1,2,7,5,2][idx]
     b.face(ids,c[idx])
  last=row
 b.face(row[::-1],c[4])
def cleanse(b):
 # Bright nacre winglets frame a jade teardrop, each feather has a separate spine.
 b.ring((0,.56,-2.19),10.67,.68,gold,n=56,k=10)
 b.ring((0,.56,-2.19),11.73,.19,light,n=60)
 b.ring((0,.56,-1.88),9.61,.16,G('3ffeb7'))
 for s in (1,-1):
  with b.at(scale=(s,1,1)):
   for i in range(3):
    b.pearl(polar(11.72,53+i*10,-1.45),.51 if i==0 else .31,pearl,10,5)
   b.tube([(0,-10,-2,1.4),(6,-8.75,-1.8,1.7),(12.74,-5.59,-1.92,1.22),(15.12,.32,-1.1,.57),(14.76,4.,-.79,.08)],.01,M('138274'),n=11,sub=4)
   for k in range(3):
    h=8.9-4.13*k
    w=13.91-.45*k
    path=[(.48,-10.-.2*k,-1.15+k,1.21,1.),(5.91+k*.4,-6.42-1.58*k,-.63+k,1.61,1.5),
          (9.62+k*.81,-1.3-2.9*k,-.15+k,2.44-.33*k,1.64),(12.03+k*.44,3.18-3.43*k,.04+k,1.54,.97),(w,h,.36+k,.04,.035)]
    b.blade(path,[blueSteel,sea,pearl,pearl,M('feeaac'),pearl,C('97f7e4'),M('9de5cc')],4,.97)
    b.tube([(x,y,z+dh+.012,.168 if i in (1,2)else .036)for i,(x,y,z,r,dh)in enumerate(path)],.08,gold,6,4)
   b.tube([(.74,-10.96,2.),(5.73,-8.97,2.23),(10.75,-7.71,2.22),(14.67,-4.13,1.92),(15.05,-.31,1.69)],.36,gold,n=9,sub=4)
   b.cut((7.73,7.37,-.5),1.45,jade,8,h=1.45,a=55,oval=.65)
   flare(b,(10.48,9.12,.26),1.51,G('b8ffe6'))
   b.pearl((6.79,11.02,.17),.64,G('5fffd8'),10,7)
   b.blade([(0,-10.,2,.34,.51),(4.95,-9.43,2.72,1.63,1.12),(7.93,-8.1,2.02,1.29,1.09),(10.37,-5.36,1.85,.03,.1)],jade,4,outline=(.18,gold,6))
   b.pearl((3.86,-8.41,3.39),.42,pearl,10,6)
 with b.at((0,.58,.11),scale=1.078):droplet(b)
 b.plate(star(3.54,.305),3.99,.53,[gold,white,white,snow],.1)
 b.pearl((-.23,-.06,4.21),.74,snow,16,8)
 b.tube([(-1.93,-3.68,3.25,.08),(-3.04,-2.62,3.1,.22),(-3.25,-1.41,3.35,.085)],.12,G('b0ffec'),n=7,sub=4)
 with b.at((0,-10.44,3.67),45):
  b.plate(regular(4,3.23,45),0,1.,[brass,gold,light,sea],.28)
  b.set((0,0,.71),1.55,sun)
 b.pearl((0,-13.91,2.82),.85,G('7affd0'),14,9)
 flare(b,(0,13.75,1.73),2.16,light)
 glisten(b,(-2.71,3.47,2.95),1.31,-16)
 glisten(b,(1.23,-9.87,5.012),.91,-20)
 b.tube([(-2.7,.716,3.65,.043),(-2.6,1.66,3.51,.184),(-2.34,2.74,3.22,.089)],.16,G('73ffce'),7,4)
 b.tube([(2.72,-3.9,2.89,.089),(3.57,-2.52,3.18,.173),(4.,-.46,2.91,.047)],.1,G('3eedc5'),7,4)
 b.pearl((-1.5,5.3,2.43),.23,G('a1ffcb'),9,5)
 
def eclipse(b):
 # Black centre occludes the far side of the disc and cuts the corona cleanly.
 deep=O('100726');lilac=G('ca8fff');plasma=L('f59aff')
 b.pearl((0,0,0),8.42,deep,48,30,s=.87)
 b.pearl((0,0,.68),7.76,black,49,31,s=.986)
 b.ring((0,0,2.65),7.53,.34,lilac,64,9)
 b.ring((0,0,2.35),8.02,.27,G('7641ff'),68,9)
 b.ring((0,0,2.57),7.39,.139,L('fff5ff'),61,7)
 b.ring((0,0,3.49),7.29,.19,L('ffcaff'),61,7)
 b.ring((0,0,3.57),7.51,.17,G('9323fd'),63,7)
 b.ring((0,0,3.86),7.14,.13,G('6e37fe'),60,7)
 for j in range(26):
  a=360*j/26.
  b.bar(polar(8.19,a,2.71),polar(8.52+(j%4)*.07,a-3.,2.72),.071,violet[4] if j%2==0 else light,5,.064)
 b.ring((0,0,1.91),8.76,.104,light,66,6)
 rng=random.Random(228)
 # Tilt the split disc twice so the near side rises across the dark lens.
 with b.at((0,0,0),a=18,x=-64):
  b.ring((0,0,.0),9.05,.51,plasma,60,8)
  b.ring((0,0,.18),9.58,.168,G('ede6ff'),64,6)
  b.ring((0,0,0),10.12,.36,G('9826ff'),64,7)
  b.ring((0,0,.02),10.84,.31,E('6922ec'),64,7)
  b.ring((0,0,.11),11.47,.12,G('fbb973'),64,7)
  for i in range(4):
   a0=i*89.
   path=[]
   for k in range(25):
    u=k/24.;q=sin(pi*u)
    x,y,z=polar(11.24+u*4.65,a0+210*u,i*.21)
    path.append((x,y,z,.03+q*(.58+.11*i),.025+q*(.32+.09*i)))
   t=[C('3a22e5'),blueSteel,violet[3],violet[4],G('8be3ff'),G('3844ff'),violet[1],violet[3]]
   if i%2==0:t=[copper,rim,G('ff5309'),brass,gold,G('ff7712'),G('ffb72f'),L('fff4a4')]
   b.blade(path,t,sharp=1.28)
   b.tube([(x,y,z+h,.06+q*.18)for x,y,z,q,h in path],.16,light if not i%2 else G('94baff'),6)
  for j in range(33):
   a=rng.uniform(0,360);r=rng.uniform(12.17,17.25)
   if abs(sin(radians(a)))<.32:r=min(15.75,r)
   with b.at(polar(r,a,rng.uniform(-1.1,1.35)),a=rng.randrange(360),x=rng.randrange(54)):
    b.cut((0,0,0),rng.uniform(.21,.83),violet if j%3 else sun,5,h=1.69,oval=1.32)
 for s in (1,-1):
  with b.at(a=0 if s==1 else 180):
   path=[]
   for j in range(21):
    t=j/20.;q=sin(pi*t)
    x,y,z=polar(8.06+2.86*t,55+125*t,1.16+.8*t)
    path.append((x,y,z,.04+q*.64,.08+q*.71))
   b.blade(path,[gold,brass,brass,violet[1],violet[2],violet[5],G('f579ff'),violet[2]])
   flare(b,(-4.1,9.87,.36),1.35,plasma)
   b.pearl((1.9,10.33,-.6),.38,G('7c90ff'),10,5)
   b.pearl((5.26,9.7,-.3),.69,light,10,6)
   flare(b,(6.59,10.14,-.12),.66,snow)
   glisten(b,(9.4,6.09,.53),.9)
   glisten(b,(11.77,3.29,4.06),1.21,13)
def evaporation(b):
 # Three nested tongues at different depths. The yellow blaze is inset in ruby.
 wine=E('840c29');red=C('ef161c');scarlet=G('ff3613');core=L('ffbc1c')
 b.ring((0,-1.92,-1.23),10.75,.39,copper)
 b.ring((0,-1.92,-1.23),10.24,.16,G('ff5b18'))
 b.pearl((0,-3.65,-1.84),8.05,O('641232'),30,17,s=.54)
 for s in (-1,1):
  with b.at(scale=(s,1,1)):
   b.blade([(.01,-13.33,-.86,.67,.44),(5.16,-11.43,-.56,2.67,2.06),(9.97,-6.81,-.96,2.47,1.88),(12.86,-.93,-.73,1.35,1.45),(12.71,4.97,-.6,.06,.05)],
           [black,dusk,bronze,onyx,dusk,O('2b2041'),H('71384b'),light],3,outline=(.22,gold,7))
   b.tube([(.17,-14.,.4,.4),(6.,-12.24,.33,.43),(11.62,-7.52,.42,.32),(13.02,-2.59,.25,.06)],.12,light,7,4)
   b.blade([(10.,-5.,.08,.4,.25),(11.94,-1.,.67,1.35,1.01),(14.37,2.81,1,.84,.9),(14.21,7.14,1.22,.04,.05)],
           [brass,red,brass,wine,copper,red,G('fb5b1b'),gold],3)
   b.cut((11.68,7.26,1.68),.82,ruby,6,h=1.41,oval=1.86)
   b.pearl((9.83,10.14,1.47),.44,core,9,6)
   b.pearl((14.28,-5.72,1.27),.47,gold,10,6)
 def flame(path,tint,sub=4):
  b.blade(path,tint,sub,sharp=1.19)
 t1=[wine,wine,brass,red,ruby[0],red,scarlet,ruby[3]]
 t2=[red,wine,copper,red,ruby[1],scarlet,G('ff8511'),red]
 t3=[ember,red,scarlet,ember,G('ff6909'),G('ff9f13'),core,G('ff7113')]
 flame([(-2,-10,.62,.31,.61),(-2,-5.,.51,6.7,3.43),(-3.17,.96,.58,4.56,2.57),(-.87,6.25,.68,3.84,2.24),(1.63,10.89,.78,2.03,1.51),(.42,15.79,.77,.06,.03)],t1)
 flame([(-4,-9.,.7,.51,.36),(-7.57,-4.,.66,3.09,1.86),(-8.,.4,.52,2.79,1.54),(-7.03,5.01,.58,1.63,1.11),(-8.19,10.88,.85,.06,.04)],t2)
 flame([(1.5,-9.,1.06,.31,.55),(6.54,-4.75,.78,3.62,2.86),(7.23,.29,.75,3.53,2.16),(5.72,5.68,.61,2.21,1.36),(6.91,11.77,.36,.07,.05)],t1)
 flame([(.2,-9.,3.02,.6,.68),(-1.96,-4.81,3.,5.12,2.99),(-1.8,-.76,2.44,3.78,2.21),(1.11,5.33,2.24,2.47,1.05),(1.77,11.19,1.85,.04,.06)],t2)
 flame([(1.1,-9.71,2.43,.71,.76),(4.76,-5.66,2.86,2.69,1.93),(4.89,-1.01,2.63,2.39,1.77),(7.31,4.08,1.96,.03,.08)],t3)
 flame([(-2.14,-9.69,4.09,.75,.51),(-4.25,-6.56,4.52,2.71,1.93),(-4.37,-2.69,4.13,1.93,1.24),(-6.83,3.63,2.49,.04,.07)],t3)
 flame([(-.5,-10.,4.36,.13,.2),(.37,-5.98,5.71,4.42,1.8),(-.66,-1.09,4.78,2.48,1.31),(1.24,5.78,3.44,.05,.05)],t3)
 flame([(.12,-10.64,6.25,.51,.41),(-.05,-6.25,7.03,2.39,1.24),(.57,-4.,6.84,1.49,.96),(-.24,-1.16,6.42,.06,.09)],
       [gold,ember,gold,ember,core,L('ffdf51'),L('fff7be'),L('ffec86')])
 for s in (-1,1):
  with b.at(scale=(s,1,1)):
   for k in range(3):
    with b.at((k*3.+.27,k*1.41-11.69,4.7-k*1.06),a=10):
     b.blade([(-1.8,-1.7,0,.91,.36),(1.1,0,.12,1.82,1.13),(4.,4.,.41,.06,.2)],[brass,bronze,copper,brass,dusk,onyx,H('45223a'),light],2,outline=(.176,gold,6))
   b.tube([(0,-14.07,6.45,.43),(3.76,-12.29,5.93,.43),(8.92,-9.42,3.,.27),(11.57,-5.12,2.18,.04)],.1,gold,8,3)
 with b.at((0,-11.93,6.74),45):
  b.plate(regular(4,3.07,45),0,1.2,[brass,bronze,light,brass],.24)
  b.set((0,0,.61),1.63,ruby,n=8)
 glisten(b,(-1.11,-11.2,8.94),.88,9)
 glisten(b,(-7.75,-4.27,4.3),.71,6,L('ffc851'))
 glisten(b,(4.31,1.08,4.12),1.03,3,L('fff4a3'))
 for path in [
     [(-6.78,-5.01,3.42,.042),(-7.92,-1.24,2.47,.29),(-7.48,2.22,1.93,.18),(-7.3,5.13,1.86,.022)],
     [(-3.67,1.05,3.29,.07),(-1.71,4.82,3.16,.34),(.53,8.36,2.59,.15),(1.28,11.36,2.19,.027)],
     [(7.33,-4.68,3.63,.04),(8.22,-1.15,2.91,.18),(7.48,2.21,2.71,.064)]]:
  b.tube(path,.2,G('ff8b1b'),7,4)

def power(b,i):
 if i==20:snowflake(b)
 elif i==21:cleanse(b)
 elif i==22:eclipse(b)
 elif i==7:evaporation(b)
 else:raise ValueError(i)
