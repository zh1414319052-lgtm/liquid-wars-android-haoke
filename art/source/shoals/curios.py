# SPDX-License-Identifier: GPL-3.0-or-later
"""Nineteen more ways to change the tide."""
from powers import *
def mirror(b,sign):return b.at(scale=(sign,1,1))
def scroll(b,points,r=.22,m=gold,z=0):
 b.tube([(x,y,z,w*r)for x,y,w in points],r,m,7,sub=4)
def ribbon(b,pts,m,g=gold,w=.16,sub=4,sharp=1.):
 b.blade(pts,m,sub,sharp,outline=(w,g,7)if w>0 else None)
def nut(b,p,r=1.,m=gold):
 b.disk(p,r,.76*r,[brass,m,light],.176*r,n=8,a=22.5,polish=False)
 b.disk(V(p)+Z*.366*r,r*.68,.14*r,[brass,m,m],.061*r,n=10)
 with b.at(p,-38):
  b.bar((-.45*r,0,.458*r),(.45*r,0,.458*r),.088*r,bronze,n=5)
def grow(b):
 # Clear beads are compressed where the three new cells meet.
 for j,(x,y,z,r) in enumerate([(-5.84,3.57,-.14,7.12),(5.84,3.57,-.06,7.12),(.0,-6.15,.21,7.49)]):
  with b.at((x,y,z),-10*j):
   hues=[O('11223a'),M('0c7845'),C('04ac67'),C('09d974'),C('3afe94'),G('96ffe4'),G('c7fff3')]
   if j==2:hues=[O('154123'),E('218624'),C('37c31b'),C('79dc19'),C('b5ff38'),C('cfff86'),G('eeffaa')]
   b.spin((0,0,0),[(r*sin(t),r*cos(t))for t in (-1.521,-1.12,-.67,-.33,.03,.33,.67,.96,1.23,1.48,1.556)],
         [hues[i] for i in (0,1,1,2,2,3,3,4,4,4)],32)
   b.ring((0,0,-.31),r,.23,gold,n=28,k=7)
   b.tube([(-.75*r,.12*r,.67*r,.09),(-.67*r,.4*r,.643*r,.28),(-.5*r,.58*r,.665*r,.43),(-.19*r,.67*r,.737*r,.16)],.2,hues[-1],9,4)
   b.tube([(.3*r,-.68*r,.682*r,.068),(.57*r,-.56*r,.615*r,.22),(.71*r,-.29*r,.673*r,.07)],.14,hues[-2],9,4)
   for dx,dy,s in [(-.75,-.16,.074),(-.33,.43,.063),(.49,.684,.054),(.63,.42,.098),(.77,.05,.044),(.79,.22,.031)]:
    b.pearl((dx*r,dy*r,r*sqrt(1-dx*dx-dy*dy)),r*s,hues[-2],10,7)
 with b.at(a=16,x=-34,y=13):
  b.ring((0,0,0),15.03,.52,gold,n=64,k=10)
  b.ring((0,0,0),15.68,.163,light,n=61,k=6)
  for k in (12,95,179,218,313):b.pearl(polar(15.,k),.865,light,11,8)
 for a in (90,210,330):
  with b.at(a=a):
   for s in [-1,1]:
    with b.at(scale=(1,s,1)):
     b.blade([(5,0,-.2,.28,.6),(10.5,.29,-.51,1.98,1.81),(13.22,.98,-.42,1.31,1.09),(15.55,2.72,-.22,.04,.1)],jade,3,outline=(.16,gold,6))
 p=[(-2.14,6.99),(-2.14,2.14),(-6.99,2.14),(-6.99,-2.14),(-2.14,-2.14),(-2.14,-6.99),(2.14,-6.99),(2.14,-2.14),(6.99,-2.14),(6.99,2.14),(2.14,2.14),(2.14,6.99)]
 b.plate(p,7.62,2.13,[brass,gold,light,gold],.48)
 with b.at((0,0,8.63),scale=.84):b.plate(p,.13,.95,[gold,pearl,white,G('fffeea')],.175)
 glisten(b,(-9.71,7.26,4.74),1.24)
 glisten(b,(9.4,-6.82,5.83),.778,28)
 flare(b,(3.62,12.65,1.56),1.43,G('adff9c'))
def quarry(b):
 ivory=[M('cc8562'),brass,T('77688b'),M('dab17e'),M('fddfa6'),pearl,G('fff4d1'),E('ffa751')]
 for i in (-1,1,0):
  s=.81 if i else 1.
  with b.at((i*8.36,(.44 if i else -.27),-.92 if i else 1.12),a=-i*5.5,scale=s,y=i*5):
   b.spin((0,3.69,.11),[(-4.,3.2),(-3.61,4.26),(-3.12,4.29),(-2.3,4.72),(1.7,4.72),(2.47,4.14),(3.12,4.36),(3.63,4.31),(4.2,3.65)],
          [copper,light,brass,dusk,bronze,gold,light,brass],n=10,a=18,axis=Y,polish=False)
   b.ring((0,5.,.1),4.58,.22,gold,24,6,axis=Y)
   b.ring((0,2.11,.1),4.66,.21,copper,24,6,axis=Y)
   b.disk((0,3.36,4.52),2.41,.86,[gold,gold,light],.24,6,polish=False)
   b.cut((0,3.4,4.99),1.84,sun if i else ruby,8,h=1.67,a=0,oval=.79)
   b.blade([(0,1.81,0,4.06,4.1),(0,-1.38,0,4.1,4.15),(-.48*i,-6.1,.84,3.15,3.27),
       (-1.54*i,-10.54,2.26,1.94,1.99),(-3.51*i,-14.65,4.08,.08,.05)],ivory,4)
   for sign in (-1,1):
    b.tube([(sign*2.26,.14,3.03,.182),(sign*1.91,-3.04,3.01,.13),(-i+sign*.83,-8.11,3.75,.018)],.18,light,6,4)
   b.plate([(-2.37,1.19),(2.37,1.19),(0,-1.01)],4.05,.47,[brass,gold,light,copper],.18)
 b.box((0,8.03,-1.52),27.,6.05,7.86,[brass,bronze,copper,E('682432')],1.5,.71)
 for s in (1,-1):
  with mirror(b,s):
   for j in range(2):
    p=[(1.06+j*5.39,8.26),(5.02+j*5.39,8.26),(6.23+j*5.39,11.55),(2.11+j*5.39,11.55)]
    b.plate(p,2.51,1.15,[dusk,H('3a2844'),brass,H('553045')],.23)
   nut(b,(12.07,8.73,2.97),1.18)
   b.blade([(6.68,10.,-.82,.88,1.),(7.38,12.22,-.8,1.91,1.87),(10.73,14.25,-1.05,.05,.11)],ruby,2)
   b.cut((13.71,-3.29,2.),1.25,sun,6,1.68,30,1.36)
   b.cut((11.66,-6.78,2.),.83,ruby,6,1.68,30,1.16)
 b.bar((-12.94,11.11,2.8),(12.94,11.11,2.8),.41,light)
 for s in (-1,1):
  with mirror(b,s):
   b.plate([(1.47,9.13),(9.42,9.13),(8.94,7.21),(5.61,6.46),(1.61,7.85)],3.1,.64,[bronze,brass,copper,O('261632')],.18)
   scroll(b,[(2.26,8.84,.9),(4.69,7.87,.88),(7.52,7.91,.69),(9.44,8.76,.15)],.22,light,3.56)
   b.pearl((5.6,7.27,3.52),.383,light,9,6)
   b.bar((10.26,6.75,2.54),(9.92,10.84,2.91),.221,light,6)
   b.plate([(2.16,9.57),(4.74,10.57),(4.35,9.62)],3.15,.66,gold,.073)
 for i in range(7):b.bar((-2.45+i*.81,9,2.69),(-2.28+i*.81,10.52,2.76),.166,ember,7)
 glisten(b,(-.91,4.04,7.35),.73)
 glisten(b,(-10.11,-1.86,2.32),.94,15,L('fff2cf'))

def portal(b):
 # Paired gates, with enamel runes and a twisted path joining them.
 for s in (-1,1):
  c=arctic if s==1 else violet
  with b.at((s*6.56,s*3.62,-s*1.5),a=-22,y=-s*28,x=-8):
   b.ring((0,0,.0),7.45,1.81,c[1],46,12)
   b.ring((0,0,.52),8.97,.454,light,48,8)
   b.ring((0,0,1.16),8.16,.4,c[3],44,8)
   b.ring((0,0,1.66),7.57,.41,c[4],47,8)
   b.ring((0,0,.65),5.74,.396,G('b7ffff' if s>0 else 'deaeff'),48,7)
   b.ring((0,0,.51),5.22,.167,L('dfffff' if s>0 else 'ca7bff'),40,6)
   for i in range(8):
    with b.at(a=45*i):
     if not i%2:
      b.plate([(6.48,0),(8.45,-2.27),(10.97,0),(8.45,2.27)],1.26,1.42,[brass,gold,light,ink],.258)
      b.cut((8.53,0,2.08),1.29,c,6,h=1.3)
     else:
      for k in [-7,0,7]:b.bar(polar(6.61,k,1.92),polar(8.08,k+3.,1.92),.13,white,5)
   for k in range(3):b.cut(polar(10.84,53+s*14*k),.72-k*.17,c,6)
 path=[(-6.3,-3.64,1.2,.23),(-5.1,-4.65,6.76,.81),(-2.4,-2.63,10.24,1.17),(.47,.33,10.57,1.34),(2.14,2.32,9.04,1.16)]
 b.tube(path,.62,gold,n=15,sub=6)
 b.tube([(x,y,z+r*.95,r*.52)for x,y,z,r in path],.52,G('ffefa1'),10,5)
 with b.at((2.12,2.4,10.06),a=-44,x=-13):
  b.plate([(-4.16,-1.18),(0,7.67),(4.16,-1.18),(0,.14)],0,1.91,[brass,gold,light,G('fff3a6')],.43)
  b.plate([(-.87,.38),(0,5.57),(.87,.38)],1.02,.27,light,.083)
 glisten(b,(-12.26,-3.2,1.4),1.31,8);glisten(b,(8.04,11.24,.84),.9)
def reset(b):
 with b.at((0,1.46,-1.)):
  b.ring((0,12.34,-.47),2.68,.62,gold,24)
  b.spin((0,11.82,.14),[(-1.59,1.62),(-.52,2.32),(.29,2.31),(.87,1.81),(1.33,1.81)], [brass,gold,light,bronze],n=20,axis=Y)
  b.spin((0,0,0),[(-3.,9.65),(-2.5,11.2),(-1.93,11.87),(-.24,11.87),(.66,11.56),(1.1,10.84),(1.46,10.73),(1.48,9.64)],
         [bronze,gold,brass,copper,gold,light,brass],56)
  b.disk((0,0,1.15),9.99,.76,[light,gold,ink],.29,48)
  b.ring((0,0,1.39),10.64,.51,light)
  b.ring((0,0,1.52),9.72,.18,brass)
  b.disk((0,0,1.47),7.58,.145,E('094465'),.04,36)
  b.ring((0,0,1.6),6.71,.118,copper,38,6)
  b.plate(star(6.53,.41,8,22.5),1.68,.18,[blueSteel,blueSteel,blueSteel,E('12264c')],.08)
  for i in range(48):
   with b.at(a=i*7.5):
    if not i%4:
     if not i%12:
      b.plate([(6.32,0),(8.61,-.83),(9.4,0),(8.61,.83)],2.01,.88,[gold,brass,light,pearl],.18)
     else:b.bar((7.43,0,1.94),(9.14,0,1.94),.36,light,7)
    else:b.bar((8.73,0,1.78),(9.26,0,1.78),.105,M('f1dbaf'),6)
  for i,a in enumerate((64,197)):
   with b.at((0,0,2.26+i*.84),a):
    b.plate([(-1.76,-.67),(2.,-.58),(4.91+i*-1,-1.),(8.13-i*2,0),(4.91+i*-1,1.),(2.,.58),(-1.76,.67)],0,.97,[gold,brass,light,pearl],.173)
  b.set((0,0,3.63),1.45,ruby)
  b.ring((0,0,-2.73),7.7,.46,light)
  for i in range(4):nut(b,polar(6.,i*90,-3.1),.8)
 path=[]
 for k in range(42):
  t=k/41.;q=sin(1.47*t)
  x,y,z=polar(12.27+1.11*t,45-t*221,2.48+t*2.8)
  path.append((x,y+1.62,z,.19+q*1.46,.076+q*.91))
 b.blade(path,[E('045c63'),brass,sea,sea,C('06a88a'),C('18f0a3'),G('72ffcc'),C('27b29e')],outline=(.2,gold,6))
 b.plate([(-17.11,-.01),(-9.39,-1.12),(-14.21,6.46)],5.46,2.18,[brass,gold,light,C('17e99b')],.41)
 b.plate([(-15.85,.68),(-11.52,.05),(-14.01,4.52)],6.55,.34,G('7fffc6'),.098)
 glisten(b,(6.5,9.9,2.26),.991)
 glisten(b,(-12.72,-3.29,6.46),.85)
def crossing(b):
 for s in (1,-1):
  with mirror(b,s):
   b.box((10.21,0,-1.41),5.45,23.,5.65,blueSteel,.74,.38)
   for k in range(5):
    with b.at((10.32+(k%2)*1.52,k*4.91-9.82,.04),a=(k-2)*3.6):
     b.box((0,0,0),6.65-1.2*(k%2),4.66,6.27,[ink,rim,blueSteel,H('405180')],.69,.5)
     if not k%2:
      b.box((0,0,3.15),4.66,3.31,1.06,[brass,gold,light,ink],.56,.29)
      b.cut((0,0,3.81),1.16,arctic,8)
     else:
      b.tube([(-1.81,-2.2,3.16),(.1,-.47,3.26),(-.6,.66,3.26),(.77,2.26,3.06)],.145,G('2db7ff'),6)
   for k in range(3):b.cut((15.14,-1.51+k*1.85,1.66),(.36,.69,.41)[k],arctic,6)
 for s in (1,-1):
  with b.at((0,s*4.97,4.84),a=0 if s==1 else 180):
   q=G('58eaff') if s==1 else G('ffe581')
   c=C('10bff7') if s==1 else C('ff9d19')
   outline=[(-10.4,2.44),(2.66,2.44),(2.66,5.57),(14.72,0),(2.66,-5.51),(2.66,-2.44),(-10.4,-2.44),(-8.41,0)]
   b.plate(outline,.0,1.76,[ink,blueSteel,white,c],.43)
   b.plate([(-7.93,1.22),(4.02,1.22),(4.02,3.46),(11.38,0),(4.02,-3.46),(4.02,-1.22),(-7.93,-1.22),(-6.69,0)],.91,.61,[c,c,c,q],.226)
   b.plate([(4.57,-.72),(11.26,0),(4.57,.72)],1.24,.17,white,.06)
   for i in range(2):
    with b.at((-11.47-i*2.57,0,0)):
     b.plate([(-1.62,2.46),(0,2.46),(1.68,0),(0,-2.46),(-1.62,-2.46),(-.15,0)],0,1.69,[blueSteel,silver,white,c],.28)
   glisten(b,(6.3,1.77,1.37),.74)
def escutcheon(b,a=0,scale=1.,metal=gold,col=E('0a4dd0')):
 # Convex outline, with a solid gallery on the reverse.
 outline=[(0,-15.76),(5.27,-12.93),(9.67,-8.73),(12.17,-3.84),(12.96,.83),(13.49,10.12),(8.34,10.79),(4.16,12.62),(0.,15.29),(-4.16,12.62),(-8.34,10.79),(-13.49,10.12),(-12.96,.83),(-12.17,-3.84),(-9.67,-8.73),(-5.27,-12.93)]
 for z,d,k,m,bevel in [(-.91,4.49,1.,[brass,bronze,metal,metal],.66),(1.34,1.19,.936,[brass,brass,light,dusk],.39),(1.93,.99,.882,[brass,metal,light,metal],.24),(2.52,.84,.793,[metal,light,blueSteel,col],.38)]:
  with b.at(a=a,scale=scale*k):b.plate(outline,z/(scale*k),d/(scale*k),m,bevel)
 for s in (-1,1):
  with mirror(b,s):
   b.tube([(5,-6,-3.),(5,-4,-6.2),(5.,0,-6.52),(5,4,-6.2),(5.,6,-3.)],.86,T('652818'),10,3)
   for y in (-6.,6.):b.disk((5.,y,-3.11),1.72,.53,brass,.2,15)
def guard(b):
 escutcheon(b)
 for s in (-1,1):
  with mirror(b,s):
   b.plate([(0,10.67),(3.48,8.43),(9.96,7.63),(9.57,-1.04),(7.84,-4.77),(5.25,-7.84),(0,-11.31)],3.01,.315,C('1367e5') if s<0 else E('0736a7'),.12)
   for x,y,r in [(11.74,8.77,.71),(11.09,-.44,.6),(7.96,-7.83,.57),(4.44,-11.23,.55),(4.17,10.32,.51)]:
    b.pearl((x,y,2.18),r,light,10,6)
   scroll(b,[(.22,-12.71,.67),(4.44,-9.62,1.4),(7.22,-6.81,.94),(7.07,-4.92,1.23),(6.11,-5.39,.35)],.26,light,3.43)
   scroll(b,[(8.08,-5.53,.22),(8.09,-3.33,.82),(6.77,-2.48,.51),(4.95,-3.28,.08)],.19,light,3.39)
   scroll(b,[(.07,12.36,.14),(4.86,9.2,1.),(9.53,8.7,.94),(10.82,6.98,.94),(9.8,4.6,.083)],.25,light,3.22)
   for k in range(3):
    with b.at((4.13+k*1.37,4.81-k*.64,3.67),a=k*-13):
     ribbon(b,[(-1.54,-1.62,0,.08,.06),(.22,.38,0,.49,.51),(2.,1.63,0,.06,.15)],
       [brass,gold,copper,gold,light,white,light,gold],w=.0,sub=3)
 b.plate(star(10.42,.348),3.74,1.58,[brass,gold,light,brass],.44)
 for i in range(4):
  with b.at(a=i*90):
   b.blade([(0,0,4.62,2.69,1.69),(2.27,0,4.62,2.21,1.19),(9.73,0,4.62,.04,.05)],
    [brass,brass,gold,brass,gold,white,G('fff6af'),gold])
 b.set((0,0,5.98),2.92,arctic,gold,12)
 b.cut((0,12.49,3.36),1.36,arctic,6,1.12,0,1.42)
 for y in (-11.27,10.29):b.pearl((0,y,3.67),.53,light,9,6)
 glisten(b,(-1.35,1.43,7.92),1.29,7)
 glisten(b,(-11.6,9.06,2.69),1.16)
def truce(b):
 # One golden band passes behind, the cool band in front. A velvet bow joins both.
 for s in (1,-1):
  c=arctic if s==1 else sun
  with b.at((s*5.86,-1.67,-s*.42),a=-s*24,y=-s*13,x=s*31):
   b.ring((0,0,.0),7.93,2.03,C('168bcc')if s>0 else brass,46,12)
   b.ring((0,0,.68),6.32,.38,white,47,7)
   b.ring((0,0,.74),9.51,.39,gold,47,7)
   b.ring((0,0,1.13),8.16,1.11,c[3],47,9)
   for a in (0,90,180,270):
    with b.at(a=a):
     b.plate([(6.15,-1.48),(9.67,-1.32),(9.67,1.32),(6.15,1.48)],1.73,1.41,[brass,gold,light,c[1]],.26)
     b.cut((7.94,0,2.59),1.17,c,8)
     for k in (-17,17):b.pearl(polar(8.06,k,2.22),.46,pearl,9,6)
 red=[E('d00a31'),pink[1],ruby[0],pink[1],ruby[1],pink[3],C('f72949'),pink[2]]
 for s in (-1,1):
  with mirror(b,s):
   ribbon(b,[(0,6.91,-1.3,.6,.34),(4.22,7.46,-1.53,1.53,.95),(8.19,10.89,-1.71,1.73,.95),(9.55,13.83,-1.67,.09,.1)],red)
   ribbon(b,[(1.,7.62,-1.22,.8,.18),(5.73,9.69,-1.13,1.61,.74),(6.24,12.04,-1.43,.82,.47),(3.49,12.1,-1.43,.62,.61),(1.,9.42,-1.18,.71,.48)],red)
   b.pearl((s*.1+2.15,8.85,1.72),2.46,C('f82b49'),18,11)
   for j in range(3):
    with b.at((4.41+j*3.01,-11.52+j*1.39,.17),a=15+j*21):
     ribbon(b,[(-1.,-2.74,.2,.07,.11),(0,.11,.42,.911,.65),(-.29,2.87,.54,.04,.04)],jade,sub=3,w=.13)
   scroll(b,[(0,-14.,.38),(6.12,-12.92,1.07),(10.62,-10.95,.65),(14.4,-7.3,.35)],.27,gold,.09)
 b.plate(loop([(0,9.83),(-2.52,11.65),(-5.01,10.43),(-5.25,7.61),(0,3.06),(5.25,7.61),(5.01,10.43),(2.52,11.65)],4),4.01,1.59,[brass,gold,light,ruby[1]],.36,True)
 with b.at((0,8.53,4.84)):
  b.cut((0,0,0),2.37,pink,8,h=1.27)
 glisten(b,(-1.34,9.77,6.15),.91)
 glisten(b,(13.67,.31,4.9),.96)
def inhibit(b):
 for j in range(3):
  p=polar(4.79,30+120*j,-.22)
  b.pearl(p,5.31,C('0bd592' if j!=2 else '53d931'),26,14)
  b.tube([p+V((-4.34,.84,3.06)),p+V((-3.24,3.41,2.78)),p+V((-2.27,3.93,2.89))],.27,G('9fffea'),7,4)
 b.ring((0,0,.81),11.66,2.21,E('75113a'),58,13)
 b.ring((0,0,1.26),13.48,.44,light)
 b.ring((0,0,1.51),9.81,.33,white)
 b.ring((0,0,2.24),11.68,1.31,C('ff1552'),53,12)
 b.ring((0,0,3.06),11.24,.17,G('ff5989'))
 for j in range(8):
  with b.at(a=j*45):
   if j%2==0:
    b.plate([(9.72,0),(11.53,-2.05),(14.85,0),(11.53,2.05)],3.14,1.05,[copper,gold,light,dusk],.23)
    b.cut((11.9,0,3.78),1.33,pink,n=8)
   else:
    for a in (-16,0,16):b.pearl(polar(11.62,a,3.38),.39,light,10,6)
 with b.at((0,0,5.75),a=43):
  b.box((0,0,0),28.61,4.67,2.73,[brass,bronze,light,gold],1.23,.61)
  b.box((0,0,1.48),27.43,3.67,.98,[ruby[0],ruby[1],pink[3],C('ff134d')],.92,.42)
  b.bar((-11.87,1.09,1.96),(11.87,1.09,1.96),.15,G('ff8ba7'),6)
  for s in (1,-1):nut(b,(11.98*s,0,2.13),.89,light)
 glisten(b,(-8.22,9.19,3.26),1.09,-13)
 glisten(b,(4.71,6.13,7.87),.71,16)

def seal(b):
 # Riveted counterweight and a striped, enameled "sealed" boss.
 iron=H('3e5079')
 for j in range(-1,2):
  with b.at((0,j*7.06,0)):
   w=23.4-j*1.68
   b.box((0,0,0),w,6.96,7.21,[ink,onyx,blueSteel,iron],.91,.74)
   b.box((0,0,3.55),w-2.41,4.81,.54,[blueSteel,rim,rim,H('364067')],.48,.25)
   b.bar((-w*.41,1.91,3.81),(w*.41,1.91,3.81),.15,blueSteel,7)
 for s in (1,-1):
  with mirror(b,s):
   b.box((7.95,.12,-.28),4.63,24.36,9.32,[brass,dusk,copper,bronze],1.17,.47)
   b.box((7.95,.26,4.71),3.82,22.14,.87,[brass,copper,gold,M('d2862d')],.82,.29)
   b.box((7.95,.14,5.02),2.24,19.94,.55,[light,brass,bronze,dusk],.41,.19)
   for k in (-1,1):
    nut(b,(7.95,k*7.77,5.5),2.,gold)
    b.plate([(4.19,9.88*k),(1.09,9.88*k),(4.02,13.22*k)],.84,1.98,[brass,brass,gold,brass],.34)
   b.bar((10.79,-2.73,4.01),(10.69,2.82,3.88),.53,rim)
   b.box((11.57,0,.24),3.06,5.73,9.16,[brass,ink,blueSteel,rim],.44,.33)
   b.cut((11.56,0,4.84),1.19,ruby,6,1.17,0,1.55)
 b.disk((0,0,4.78),7.59,2.97,[onyx,brass,light],.61,8,polish=False,a=22.5)
 b.disk((0,0,6.36),6.67,.85,[dusk,bronze,dusk],.31,8,polish=False,a=22.5)
 b.disk((0,0,6.89),6.08,.76,[C('920e17'),C('d91c22'),C('e52327')],.27,8,polish=False,a=22.5)
 b.ring((0,0,7.33),4.91,.134,G('ff9835'),36,6)
 b.box((0,0,7.52),10.65,3.81,1.44,[brass,gold,light,white],.44,.34)
 b.box((0,0,8.19),9.37,2.36,.44,[gold,pearl,G('fff2a9'),L('fff0c1')],.33,.11)
 for y in (3.31,-3.31):b.pearl((0,y,7.21),.54,light,10,6)
 glisten(b,(-7.61,8.64,6.65),1.11)
 glisten(b,(4.06,-.77,8.61),.66)
def thaw(b):
 # The sun rises through three visibly curling waves of heat.
 hot=[copper,bronze,ruby[0],ruby[1],G('ff5327'),G('ff9010'),G('ffdd74'),M('ff9c37')]
 with b.at((.63,4.52,0)):
  b.ring((0,0,0),7.65,.35,light,40)
  for j in range(12):
   with b.at(a=30*j):
    z=11.33-1.56*(j%2)
    b.blade([(6.87,0,.06,.71,.47),(8.92,.46,.17,1.45,.94),(z,1.49,.61,.04,.12)],hot,3)
  b.spin((0,0,.01),[(-2.,4.7),(-1.,6.48),(.24,6.89),(1.43,6.12),(2.05,5.83),(3.28,4.93),(4.21,3.09),(4.47,1.37)],
         [bronze,copper,gold,G('ff7e10'),G('ffa710'),G('ffcd45'),G('ffec89')],n=36)
  b.ring((0,0,1.29),6.57,.26,G('fff89b'),40,7)
  b.tube([(-4.83,.77,3.38,.08),(-3.77,2.84,3.46,.32),(-1.46,4.47,3.49,.06)],.16,G('fff2bc'),7,4)
 waves=[
  [(-15,-2.34,4,.04,.05),(-10.27,2.67,4.45,1.64,1.41),(-4.18,3.72,4.77,2.14,1.83),(3.51,1.23,4.94,1.74,1.21),(10.23,.11,4.77,1.35,1.11),(14.62,3.02,4.49,.06,.09)],
  [(-13.82,-8.16,4.88,.04,.08),(-8.4,-3.12,5.46,1.94,1.64),(-2.54,-2.13,5.87,2.26,1.78),(6.9,-5.34,5.8,1.67,1.14),(12.29,-4.39,5.56,1.47,.96),(14.62,-1.49,5.4,.07,.09)],
  [(-11.84,-12.45,5.16,.04,.03),(-6.84,-8.97,5.61,1.44,1.16),(-1.52,-8.07,5.85,1.97,1.37),(6.08,-10.18,5.94,1.32,1.19),(12.54,-8.48,5.66,.06,.11)]]
 for k,path in enumerate(waves):
  c=[hot,[ruby[0],ruby[2],copper,ruby[1],ruby[0],G('ff611a'),G('ffae21'),C('fa1515')],ruby][k]
  ribbon(b,path,c,g=light if k==0 else gold,w=.22,sub=5)
  b.tube([(x,y,z+h,.071 if i in (0,len(path)-1)else .19)for i,(x,y,z,w,h) in enumerate(path)],.19,white if not k else G('ffaa2b'),6,5)
 for s in (-1,1):
  with mirror(b,s):
   b.cut((11.,6.34,2.73),1.,sun,6,1.21,36,1.47)
   b.pearl((12.04,-7.07,5.),.43,L('ffda51'),10,6)
 glisten(b,(-3.18,8.14,4.17),.97,16)
 glisten(b,(6.24,-3.26,7.06),.79,-16)
def anchor(b):
 # Cobalt flukes, bronze stock and a double twisted rope.
 steel=[H('202949'),blueSteel,brass,E('0a5da4'),blueSteel,silver,C('6cd9ff'),E('108ccc')]
 b.ring((0,10.59,.0),3.66,1.37,gold,42,12)
 b.ring((0,10.59,.0),4.79,.321,light,41,7)
 b.ring((0,10.59,.0),2.71,.26,brass,36,7)
 b.spin((0,0,0),[(-12.26,.14),(-10.68,2.43),(-8.31,2.7),(-7.89,2.33),(-6.98,1.81),(4.44,1.71),(5.,2.16),(6.35,2.19),(7.73,1.38)],
        [silver,blueSteel,light,gold,E('0a83bc'),brass,gold,light],n=16,axis=Y)
 b.bar((-.71,-6.84,1.62),(-.71,4.37,1.62),.24,G('a6f6ff'),7)
 b.bar((.81,-6.84,1.56),(.81,4.37,1.6),.16,light,7)
 b.spin((0,4.65,.3),[(-9.84,1.07),(-9.09,1.69),(-8.21,1.66),(-7.71,1.27),(7.71,1.27),(8.21,1.66),(9.09,1.69),(9.84,1.07)],
        [gold,brass,light,blueSteel,light,brass,gold],n=12,axis=X)
 for s in (-1,1):
  with mirror(b,s):
   path=[(0,-10.45,.22,2.33,2.13),(4.73,-9.46,.24,2.11,2.01),(8.24,-7.23,.17,1.67,1.79),(10.06,-3.7,.12,1.6,1.54),(10.93,-1.07,.01,1.79,1.35)]
   ribbon(b,path,steel,g=light,w=.23)
   b.tube([(x,y,z+h,.12)for x,y,z,w,h in path],.15,G('98ecff'),6,4)
   b.blade([(9.86,-5.23,.23,1.66,1.44),(10.73,-3.63,.22,4.08,2.37),(13.09,2.71,.22,.07,.07)],
    [brass,bronze,blueSteel,brass,copper,gold,white,light],outline=(.17,gold,7))
   b.blade([(10.74,-3.,2.51,.71,.15),(11.89,-.27,1.42,.055,.08)],C('3dcaff'))
   for k in range(3):
    b.ring((3.46+k*.97,4.65,.3),1.36,.32,light if k%2 else gold,18,6,axis=X)
   b.pearl((9.46,4.65,.29),1.46,gold,15,8)
   b.cut((9.53,4.66,1.68),.968,arctic,6)
 b.set((0,4.69,1.72),2.38,arctic)
 for j in range(2):
  path=[]
  for i in range(63):
   u=i/62.;a=tau*(2.39*u-.42);d=a*8+pi*j
   p=polar(2.55+cos(d)*.32,math.degrees(a))
   path.append((p.x,.75-u*7.96+sin(d)*.35,p.y))
  b.tube(path,.37,light if j else gold,7)
 b.blade([(0,-9.1,.85,2.33,1.9),(0,-11.79,.88,2.46,1.7),(0,-15.33,1.,.08,.16)],[brass,copper,gold,brass,brass,light,gold,white])
 b.cut((0,-10.76,2.74),1.31,deeps,8,1.05,0,1.29)
 glisten(b,(-1.2,5.61,3.51),1.08)
 glisten(b,(-12.17,-2.29,2.53),1.0,8)
def causality(b):
 # U shackle has a real bore and a vaulted, two-tone body.
 p=[(-7.61,.55,0),(-7.61,5.91,.03)]
 p.extend([(7.61*cos(pi-k*pi/22),5.91+7.61*sin(pi-k*pi/22),.03)for k in range(1,23)])
 p.append((7.61,.55,0))
 b.tube(p,1.86,silver,16)
 for s in (-1,1):
  with mirror(b,s):
   b.spin((7.61,4.34,.0),[(-1.31,2.16),(-.81,2.39),(.14,2.21),(.39,2.08),(.84,2.1)],[gold,brass,light,gold],n=20,axis=Y)
   b.ring((7.61,6.09,.0),1.91,.22,blueSteel,n=21,k=6,axis=Y)
   b.ring((7.61,6.71,.0),1.93,.28,light,n=21,k=6,axis=Y)
 with b.at((0,-4.93,0)):
  b.box((0,0,0),23.,17.63,8.6,[brass,bronze,gold,light],2.71,.91)
  b.box((0,0,4.35),21.85,16.26,1.47,[brass,bronze,light,gold],2.51,.44)
  b.box((0,0,5.01),20.31,14.61,1.35,[brass,dusk,gold,E('482294')],1.92,.51)
  b.box((0,0,5.46),18.67,13.16,.98,[dusk,brass,gold,E('37127b')],1.74,.25)
  for s in (-1,1):
   with mirror(b,s):
    for k in (1,-1):
     nut(b,(8.52,k*5.36,6.01),1.08)
     with b.at(scale=(1,k,1)):
      scroll(b,[(5.53,.11,.86),(7.91,1.64,1.36),(7.34,3.45,1.1),(6.45,3.17,.44)],.209,light,6.07)
    b.cut((8.11,0,6.17),1.01,violet,6,h=1.35)
  b.ring((0,0,6.04),6.37,.36,gold,n=42,k=7)
  b.disk((0,0,6.11),5.84,.71,[brass,light,M('bea35b')],.18,40)
  for j in range(12):
   with b.at(a=j*30):
    b.bar((4.88,0,6.49),(5.72,0,6.49),.149,brass,6)
  b.disk((0,1.28,6.84),3.35,1.46,[bronze,gold,light],.36,29)
  b.plate([(-1.56,1.54),(-2.66,-4.39),(2.66,-4.39),(1.56,1.54)],6.91,1.26,[brass,gold,light,gold],.37)
  hole=[(2.55*cos(t),1.31+2.55*sin(t))for t in (radians(246-i*11.55)for i in range(28))]
  hole=[(-1.78,-3.93),*hole,(1.78,-3.93)]
  b.plate(hole,7.59,.396,[brass,bronze,M('392244'),O('120a2c')],.115)
  b.tube([(-1.77,1.82,7.77),(-1.53,2.61,7.77),(-.72,3.18,7.77)],.18,C('b688ff'),7,4)
 glisten(b,(-5.28,11.44,2.05),1.26,-12)
 glisten(b,(8.42,.46,7.18),.87,16)

def nail(b):
 # A tapered hexagonal stake binds two helices at opposed angles.
 with b.at(a=11,y=9,x=22):
  for k in (1,-1):
   with b.at((0,k*2.87,0),a=k*30,x=k*62):
    b.ring((0,0,0),9.45,1.1,C('5925df') if k==1 else C('2f67ed'),47,10)
    b.ring((0,0,.36),10.51,.27,gold,48,6)
    b.ring((0,0,.26),8.43,.21,G('a262ff' if k==1 else '38dbff'),47,6)
    for j in range(4):
     b.cut(polar(9.35,j*90,1.),1.29,violet if k==1 else arctic,6,1.66)
     b.pearl(polar(9.35,j*90+32,1.),.46,light,10,6)
  b.spin((0,0,0),[(-15.57,.09),(-8.0,2.23),(6.12,3.32),(6.94,3.34),(7.55,2.67)],
         [arctic[4],silver,light,blueSteel],n=8,a=22.5,axis=Y,polish=False)
  for j in range(8):
   with b.at(y=j*45):
    b.blade([(0,-13.19,.89,.04,.09),(0,-7.84,2.12,.54,.09),(0,5.19,3.14,.67,.19),(0,6.51,3.26,.11,.12)],
     [blueSteel,blueSteel,blueSteel,arctic[1],blueSteel,C('2688ed'),G('92e7ff'),deeps[2]])
  b.spin((0,9.69,0),[(-2.86,3.63),(-2.21,4.46),(-1.47,4.31),(-.91,5.88),(-.37,6.09),(.49,6.09),(1.22,5.51),(2.18,5.33),(2.69,5.79),(3.51,5.71),(4.09,5.21)],
         [light,brass,bronze,gold,light,brass,dusk,copper,light,gold],n=24,axis=Y)
  b.ring((0,7.11,0),3.58,.32,light,25,7,axis=Y)
  for j in range(12):
   with b.at(y=j*30):
    b.plate([(0,10.55),(1.17,11.52),(0,12.46),(-1.17,11.52)],5.47,.51,[brass,gold,light,violet[j%8]],.14)
  with b.at((0,13.57,0),x=-90):
   b.ring((0,0,.04),3.99,.37,light,25)
   b.cut((0,0,.26),3.56,violet,10,h=1.08)
  glisten(b,(-2.33,9.34,5.66),1.19)
  glisten(b,(.7,-8.11,2.37),.96)
 for s in (1,-1):
  with mirror(b,s):
   b.cut((10.73,-3.36,0),1.39,violet,8,h=1.23,a=28,oval=1.41)
   b.pearl((12.71,.24,.31),.68,arctic[2],10,6)
   flare(b,(8.42,-7.29,1.49),1.25,G('a8efff'))
def fracture(b):
 # The two pieces do not meet. Each has its own raised lacquer and torn rim.
 bolt=[(4.45,16.5),(-7.04,-.79),(-1.78,.26),(-4.29,-15.91),(7.26,3.42),(1.67,2.26)]
 for s in (-1,1):
  with b.at((s*2.25,-s*1.31,-.41*s),a=-s*10,y=s*14,scale=(s,1,1)):
   p=[(.41,11.94),(6.38,10.13),(11.77,9.78),(11.27,1.13),(9.91,-4.08),(7.12,-8.53),(2.4,-12.85),(4.11,-4.91),(2.31,-4.01),(5.36,.58),(2.9,.58),(3.36,6.49),(1.17,5.86)]
   b.plate(p,0,4.37,[brass,bronze,gold,light],.68)
   inner=[(1.72,10.23),(6.42,9.19),(10.43,8.74),(9.99,1.08),(8.81,-3.73),(6.7,-7.54),(4.27,-9.54),(5.39,-4.33),(3.99,-3.93),(6.96,1.39),(4.02,1.47),(4.66,8.19),(1.92,7.2)]
   b.plate(inner,2.33,.82,[brass,brass,light,E('016867')],.23)
   b.blade([(6.54,-5.61,2.81,.14,.046),(7.89,-.91,2.9,1.21,.49),(7.04,5.6,2.91,1.59,.58),(6.31,8.17,2.85,.09,.05)],jade,sub=2)
   b.tube([(10.07,5.7,2.98),(7.81,4.28,3.71),(8.19,3.33,3.69),(5.38,2.7,3.21),(3.98,2.79,2.67)],.17,G('ffc971'),6)
   b.pearl((10.54,8.66,2.25),.55,light,9,6)
   b.pearl((9.22,-4.1,2.28),.451,gold,9,6)
   b.cut((13.02,3.18,1.75),1.26,jade,7,h=1.8,oval=1.61)
   b.cut((12.1,-2.15,1.88),1.11,sun,5,h=1.2)
   b.pearl((13.97,-5.29,1.82),.57,G('fab838'),10,5)
 b.plate(bolt,4.11,2.31,[copper,ruby[0],G('ff6419'),G('ffad16')],.59)
 with b.at((0,0,5.42),scale=.753):
  b.plate(bolt,.0,.73,[G('ffc72c'),G('ffc923'),G('ffdd67'),L('fff69b')],.27)
 glisten(b,(1.47,2.1,6.),1.26,7)
 glisten(b,(-8.67,6.79,2.5),.76)
def amulet(b):
 # A relief-folded red brocade talisman with gold embroidery, cord and tassels.
 vermilion=T('bd122c')
 with b.at((0,1.06,0),a=-8,x=-7):
  b.ring((0,11.38,.06),2.69,.49,gold,25,8)
  b.box((0,0,-.49),17.46,22.49,3.31,[bronze,dusk,brass,gold],1.68,.47)
  b.box((0,0,1.05),16.97,21.86,1.26,[brass,light,light,vermilion],1.54,.29)
  b.box((0,0,1.62),15.59,20.51,1.01,[brass,bronze,light,T('ce1724')],1.24,.35)
  b.tube([(x,y,2.16) for x,y in rounded(14.09,19.11,1.36,4)],.19,light,7,1,True)
  for j in range(-1,2):
   with b.at((j*5.27,-10.69,.04),a=j*12):
    b.ring((0,-.84,.04),1.09,.41,gold,n=14,k=6)
    b.pearl((0,-1.95,0),.91,ruby[1],12,7)
    b.disk((0,-2.66,0),1.025,.95,light,.2,14,axis=Y)
    for p in range(-2,3):
     b.tube([(.29*p,-2.84,.01,.33),(.48*p+.12,-4.26,.17,.41),(.62*p+.53,-5.84+.21*abs(p)+.54*abs(j),.23,.09)],.21,M('fc8d39')if p==1 else C('e61626'),6,3)
  for s in (1,-1):
   with mirror(b,s):
    for k in (-1,1):
     with b.at((0,0,2.16),scale=(1,k,1)):
      scroll(b,[(3.02,8.54,.39),(4.63,8.31,1.07),(5.89,6.93,1.07),(5.74,5.29,.32)],.27,light,0)
      b.plate([(4.68,6.08),(5.51,7.39),(4.74,7.85),(3.49,7.24)],.12,.32,light,.081)
    b.plate([(6.34,0),(4.36,3.82),(1.3,5.14),(1.48,4.54),(3.76,3.14)],2.28,.35,gold,.11)
  b.ring((0,-.54,2.21),5.06,.34,gold,35,7)
  b.disk((0,-.54,2.31),4.5,.41,[brass,gold,bronze],.16,8,a=22.5,polish=False)
  mark=[(-3.51,3.04),(-1.65,3.44),(.78,8.69),(2.68,8.12),(.43,3.61),(3.64,3.49),(2.83,1.81),(-1.4,1.71),(-2.09,.59),(3.39,-.71),(4.26,-2.6),(.21,-8.51),(-1.54,-8.),(1.94,-2.78),(-2.61,-2.01),(-3.94,-.24)]
  b.plate(mark,2.99,1.25,[copper,brass,light,G('ffe667')],.212)
  for y in (5.67,-5.67):
   b.plate([(-3.38,y-.4),(-2.34,y+.91),(-1.61,y-.46),(-2.42,y-.82)],2.51,.45,light,.08)
  glisten(b,(-1.39,2.63,3.69),1.04)
  glisten(b,(6.91,8.66,2.51),.88)

def decree(b):
 # Vellum rolled around two burnished handles, bound with a stamped wax seal.
 vellum=M('ffe4ac',8);coffee=H('974122');quill=T('873738')
 b.box((0,.22,-.73),19.98,20.99,1.21,[brass,coffee,light,T('ecb15f')],.69,.22)
 b.box((0,.31,.02),19.15,20.29,.62,[coffee,brass,M('fdd194'),vellum],.53,.16)
 for j in (-1,1):
  with b.at((0,j*10.32,.34),a=0 if j==1 else 180):
   b.spin((0,0,.0),[(-13.96,.67),(-13.26,1.43),(-12.53,1.44),(-12.35,1.17),(-11.14,1.21),(-10.91,1.63),(10.91,1.63),(11.14,1.21),(12.35,1.17),(12.53,1.44),(13.26,1.43),(13.96,.67)],
          [brass,light,copper,bronze,brass,H('ad5330'),brass,bronze,copper,light,brass],n=25,axis=X)
   b.spin((0,0,.14),[(-9.91,1.81),(-9.61,1.96),(9.61,1.96),(9.91,1.81)],[brass,M('ffcb81'),brass],24,axis=X)
   b.bar((-9.65,-.51,2.06),(9.57,-.51,2.06),.131,M('ffe9b8'),6)
   b.bar((-8.78,-2.96,.36),(8.78,-2.96,.36),.16,brass,6)
   for s in (-1,1):
    with mirror(b,s):
     b.ring((10.57,0,0),1.57,.41,gold,18,7,axis=X)
     b.pearl((13.76,0,0),.72,gold,12,8)
     b.tube([(8.1,-5.61,.44),(7.74,-4.26,.44),(6.01,-4.08,.44),(5.54,-3.26,.44)],.17,gold,6,4)
     b.plate([(7.48,-4.15),(8.29,-4.49),(8.79,-3.02),(7.46,-3.23)],.51,.34,brass,.079)
  b.bar((j*8.92,-7.47,.39),(j*8.92,7.47,.39),.117,brass,6)
 for j in range(4):
  for k in range(2 if j<2 else 1):
   with b.at((-6.34+k*6.59,4.06-2.47*j,.45)):
    scroll(b,[(0,.04,.66),(.81,.55+.37*cos(k+j),1.06),(2.14,.25+.23*sin(k+j),1.08),(3.36,.05+.24*sin(2*j+k),.76),(5.57-.66*sin(j*2+k),.45-.55*cos(j*3-k),.36)],.288,quill)
 scroll(b,[(-6.77,-4.56,.19),(-4.45,-4.27,1.),(-4.03,-2.88,.91),(-5.52,-4.26,.71),(-5.91,-5.53,1.07),(-3.92,-5.23,1.),(-2.66,-4.31,.39),(-.54,-4.69,.21)],.28,coffee,.58)
 with b.at((5.91,-5.77,2.71),a=7):
  for s in (-1,1):
   with mirror(b,s):
    b.plate([(.1,-3.),(1.95,-10.04),(3.06,-7.6),(6.14,-8.02),(3.2,-1.86)],.27,.81,[copper,ruby[0],gold,ruby[1]],.19)
    b.bar((2.52,-3.39,.69),(4.63,-7.51,.69),.221,gold,6)
  wax=loop([(cos(tau*i/15)*r,sin(tau*i/15)*r)for i,r in enumerate((5.22,4.34,4.91,5.08,4.33,4.61,4.93,4.34,5.13,4.61,5.26,4.42,4.79,5.1,4.53))],3)
  b.plate(wax,1.05,1.31,[ruby[0],ruby[1],ruby[7],ruby[0]],.27,True)
  b.ring((0,0,1.91),3.91,.54,C('e31923'),31,9)
  b.disk((0,0,1.78),3.65,.54,C('c20b26'),.21,29)
  b.plate(star(3.47,.41,5,90),2.42,.84,[brass,gold,light,G('ffe780')],.136)
  b.cut((0,0,3.03),1.11,sun,7)
  glisten(b,(-1.94,1.41,2.94),.76,32)
 # A little kingfisher quill.
 with b.at((6.76,1.02,1.62),a=-32):
  b.bar((0,-4.01,.0),(0,15.4,.0),.29,light,7,.125)
  for k in range(6):
   for s in (-1,1):
    with mirror(b,s):
     low=-.01+k*1.73
     ribbon(b,[(0.,low,.07,.31,.23),(1.56,low+1.91,.11,1.08,.51),(2.72-.2*k,low+4.51,.31,.04,.05)],arctic if s<0 else jade,w=.07,sub=2)
  b.cut((0,-3.91,0),.73,sun,6,1.1,0,1.86)
 glisten(b,(-12.99,11.,1.43),.94)
def cloak(b):
 # Model a hanging brocade surface with an irregular scalloped hem. Stitch the
 # reverse, turn over the edges and add a complete shell around the hollow cowl.
 amethyst=T('5c30bf');front=T('6b3bd2');back=T('271848');midnight=O('0c082d')
 def drape(u,v):
  drop=13.1+1.73*cos(pi*u*3.54)+.67*cos(pi*u*5.1)-2.26*abs(u)
  x=u*(6.08+8.37*v**.69)+sin((v-.25)*3.1)*.53
  y=5.18*(1-v)-v*drop+1.89*(1-u*u)*(1-v)
  fold=(1.38*cos(u*pi*3.32+.23)+.51*cos(u*pi*5.62+.4))*v**.68
  z=-1.13+3.51*(1.-u*u)+fold+(.96-2.23*v)*abs(u)
  return V((x,y,z))
 nu,nv=48,14
 patches=[]
 for j in range(2):
  rows=[]
  for f in range(nv+1):
   v=f/nv
   row=b.points([drape(2.*i/nu-1.,v)+Z*(-j*.62)for i in range(nu+1)])
   if rows:
    for k in range(nu):
     q=(rows[-1][k],row[k],row[k+1],rows[-1][k+1])
     b.face(q[::-1]if j else q,back if j else [front,amethyst,T('50259c')][min(2,k%16//6)],True)
   rows.append(row)
  patches.append(rows[0]+[x[-1]for x in rows[1:-1]]+rows[-1][::-1]+[x[0]for x in rows[1:-1][::-1]])
 b.stitch(patches[0],patches[1],brass,True)
 for off,rad,m in ((.0,.24,gold),(.061,.14,M('a887fe'))):
  b.tube([drape(2.*i/nu-1.,1.-off)+Z*.089 for i in range(nu+1)],rad,m,7)
 for s in (-1,1):
  for off,rad,m in ((.0,.24,gold),(.058,.13,light)):
   b.tube([drape(s*(1.-off),f/nv)+Z*.06 for f in range(nv+1)],rad,m,7)
  for a,v,r in ((.76,.64,.75),(.37,.86,.45),(.64,.81,.4),(.86,.87,.42)):
   p=drape(a*s,v)+Z*.29
   flare(b,p,r,G('b589ff'))
 # Hood has a pointed seam on top and a much darker lining.
 contour=[(0,-3.1),(5.14,-1.13),(8.29,1.73),(8.25,5.67),(5.88,10.93),(2.04,14.16),(-1.93,15.23),(-6.32,10.81),(-8.72,5.74),(-8.58,1.84),(-5.76,-1.34)]
 cap=loop(contour,4)
 def oval(x,y,z,scale):return (x*scale,(y-5.18)*scale+5.18,z)
 last=None
 for z,f in ((-5.6,.13),(-5.14,.38),(-3.56,.73),(-.45,.91),(2.24,1.),(3.91,.976),(5.67,.839),(6.77,.741),(6.24,.706),(4.6,.64),(3.41,.46),(3.36,.16)):
  row=b.points([oval(x,y,z,f)for x,y in cap])
  if last:b.stitch(last,row,front if z<6.31 and f>=.83 else light if f==.706 else amethyst if z<0 else midnight,True)
  else:b.face(row[::-1],back)
  last=row
 b.face(last,black)
 b.tube([oval(x,y,6.81,.733)for x,y in cap],.31,gold,8,1,True)
 b.tube([oval(x,y,6.72,.692)for x,y in cap],.19,C('af78ff'),7,1,True)
 b.plate([(x*.677,(y-5.18)*.677+5.18)for x,y in cap],5.81,.73,[back,black,black,O('090426')],.21,True)
 for s in (-1,1):
  with mirror(b,s):
   b.blade([(.72,4.63,6.34,.037,.06),(2.37,5.14,6.55,.81,.47),(4.69,6.26,6.51,.061,.09)],[lake,blueSteel,lake,lake,G('10f6ff'),L('a9ffff'),L('3fffea'),G('8beeff')],4)
   ribbon(b,[(.12,-2.37,4.65,.81,.57),(5.63,-1.82,3.94,1.38,.96),(9.09,1.01,3.18,1.72,1.21),(8.39,4.73,3.,.06,.05)],
    [dusk,back,back,brass,amethyst,front,violet[2],front],w=.23)
   scroll(b,[(.31,10.91,.27),(2.71,9.62,1.07),(4.85,8.39,.87),(6.57,7.26,.11)],.24,light,6.36)
   b.tube([(1.76,-2.88,4.46),(4.26,-4.04,3.89),(7.44,-3.07,2.91),(8.87,-.14,3.66)],.23,gold,7,4)
 b.set((0,-2.87,5.19),2.08,arctic)
 with b.at((-.69,12.47,6.68),a=0):
  b.plate([(-1.88,0),(0,-2.35),(1.88,0),(0,2.48)],0,.76,[brass,gold,light,brass],.26)
  b.cut((0,0,.51),1.28,violet,6,1.38,0,1.33)
 for s in (1,-1):
  with mirror(b,s):
   scroll(b,[(.6,-4.31,.35),(2.61,-6.03,1.15),(4.63,-6.54,.97),(5.59,-5.51,.18)],.17,light,3.41)
   b.pearl((4.53,-6.19,3.37),.32,light,9,6)
 glisten(b,(-1.07,-1.96,6.81),.84)
def reveal(b):
 # Moving glass pupil, lashes like sun rays and four-point glints.
 p=loop([(15.,0),(7.87,6.81),(.31,8.62),(-7.87,6.81),(-15.,0),(-7.87,-6.81),(0,-8.51),(7.87,-6.81)],5)
 b.plate(p,-.07,3.68,[brass,bronze,gold,light],.72,True)
 with b.at((0,0,1.84),scale=.91):
  b.plate(p,0,1.72,[brass,brass,light,pearl],.41,True)
 for s in (1,-1):
  with mirror(b,s):
   for j in range(2):
    path=[(0,(7.8 if j==0 else -7.9),2.54,.76,.42),(5.34,7.68 if j==0 else -7.68,2.51,1.,.63),(10.21,5.42 if j==0 else -5.42,2.52,.98,.8),(15.52,.0,1.79,.17,.17)]
    ribbon(b,path,[bronze,brass,copper,brass,brass,gold,light,gold],w=.147)
   for j in range(2):
    with b.at((4.78+4.11*j,7.35-1.92*j,1.),a=-25-13*j):
     b.blade([(0,-.7,0,.54,.46),(0,1.68,0,1.23,1.16),(0,5.21,0,.06,.1)],sun,outline=(.15,gold,6))
   b.cut((6.58,-9.09,1.31),.99,arctic,6,h=1.26,a=0,oval=1.42)
   b.pearl((11.71,-6.48,1.5),.59,gold,12,6)
 b.ring((0,0,2.51),7.04,.54,light,42,8)
 b.disk((0,0,2.87),6.97,1.01,[blueSteel,blueSteel,ink],.32,43)
 for j in range(32):
  with b.at(a=j*11.25):
   b.blade([(2.92,0,4.26,.24,.15),(4.68,0,4.19,.49,.41),(6.35,0,3.57,.44,.16)],
           arctic if j%2 else jade)
 b.ring((0,0,4.29),4.68,.397,C('0cedda'),36,8)
 b.pearl((0,0,4.02),4.38,O('0a0c28'),32,13,s=.704)
 b.tube([(-3.14,.97,6.11,.07),(-2.46,2.03,6.21,.296),(-1.37,2.91,6.29,.09)],.26,G('5fe9ee'),8,4)
 flare(b,(.11,.45,7.19),2.72,snow)
 flare(b,(-.04,11.73,1.09),3.78,light)
 flare(b,(0,-10.27,2.16),2.98,arctic[3])
 b.pearl((2.21,2.24,6.63),.43,G('b7f5ff'),9,7)
 glisten(b,(9.97,5.42,3.96),1.07)

def curio(b,i):
 return (grow,quarry,lambda part:snowflake(part,False),portal,reset,crossing,guard,evaporation,
         truce,inhibit,seal,thaw,anchor,causality,nail,fracture,amulet,decree,cloak,reveal)[i](b)
