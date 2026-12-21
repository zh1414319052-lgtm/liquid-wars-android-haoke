# SPDX-License-Identifier: GPL-3.0-or-later
"""Map tools.  Cast and enamel each relief facing upwards, with a continuous
three-part bezel that distinguishes tools from the classic power pieces."""
from jeweller import *
from powers import glisten
turq=G('54ede3');emerald=E('10b078');rust=E('c0451d');coral=E('ff4655')
pine=E('00786d');night=O('0b1432');yellow=G('ffe086');orange=G('ff8721')
aqua=G('41cfff');royal=E('344dbd');vio=E('9635e9');orchid=G('f982d6')
scarlet=E('e70e43');ash=H('55759b');honey=E('e89126');cream=E('ffeac2');coal=H('302035')
def paint(b,p,c,metal=gold,z=1.1,depth=1.,gap=.58,trim=.19):
 """Raised enamel relief, retaining a physical lip."""
 if area(p)<0:p=p[::-1]
 b.plate(p,z-depth*.31,depth+.32,[brass,metal,light,metal],trim)
 b.plate(inset(p,gap),z+.28,depth,[metal,c,c,c],trim*.87)
def wave(b,x,y,w,height,c,z=2.,diam=.54):
 pts=[(x+(t-2)*w/4.,y+a*height,z) for t,a in enumerate([-.14,1.,0.,-.87,.19])]
 b.tube(pts,diam,c,9,4)
def leaf(b,start,end,width,c,vein=light):
 p=V(start);q=V(end);mid=(q+p)*.5
 tangent=(q-p).normalized()
 normal=Z.cross(tangent)
 mid+=normal*width*.21
 pts=[p,mid-normal*width+.12*(q-p),q,mid+normal*width-.06*(q-p)]
 b.plate([v[:2]for v in pts],mid.z,width*.48,[brass,c,light,c],.19)
 b.blade([(*p,.09,.17),(*(mid+Z*(width*.245)),width*.84,.73),(*q,.06,.18)],
         [c,c,vein,c,c,c,c,c],sub=3)
 b.bar(p+Z*.3,mid+Z*(width*.28+.74),.27,vein,n=7,r2=.16)
def disk(b,x,y,z,r,c):
 b.disk((x,y,z),r,1.4,[brass,gold,c],.36,n=60)
 b.ring((x,y,z+.6),r*.91,.33,light,52)
def gem(b,x,y,z,r,m=arctic):
 b.set((x,y,z),r,m,gold,8,.161)
def wire(b,points,w,colour=gold,z=2.,sub=1):
 b.tube([(x,y,z) for x,y in points],w,colour,10,sub)
def crescent(b,x,y,r,lo,hi,z,d,g=gold):
 b.tube([V((x,y,z))+polar(r,lo+(hi-lo)*j/22.)for j in range(23)],d,g,n=8)
def haft(b,length=17,material=brass,w=.92):
 b.bar((0,-length*.5,1.),(0,length*.5,1.),w,material,12)
 for i in (-1,1):
  y=length*.42*i
  b.bar((0,y-.63,1),(0,y+.63,1.),w*1.28,gold)
 b.bar((0,-length*.23,1),(0,length*.38,1.),w*.87,light)
 for j in range(3):
  y=-length*.38+1.14*j
  b.bar((0,y,1.),(0,y+.61,1.),w*1.07,rust)
def wheel(b,x,y,z,r,c=gold,n=8):
 for j in range(n):
  with b.at((x,y,z),j*360/n):
   b.bar((0,0,0),(r+1.,0,0),.58,c,n=8)
   b.pearl((r+.43,0,0),.87,light,10,6)
 b.ring((x,y,z),r*.8,.91,c,n=44)
 b.ring((x,y,z+.46),r*.72,.26,light,n=38)
 gem(b,x,y,z+.47,r*.26,jade)
def starcompass(b,m=gold,gem0=arctic,n=4):
 b.plate(star(10.4,.287,n,45),1.31,1.08,[brass,m,light,m],.22)
 b.plate(star(7.76,.28,n),1.86,1.17,[brass,light,white,light],.15)
 gem(b,0,0,2.67,2.73,gem0)
def anchor(b):
 b.ring((0,9.,1.74),2.51,.98,light,30)
 b.ring((0,9.,2.16),2.44,.39,orange,30)
 wire(b,[(0,7.2),(0,-8.5)],1.59,gold,1.3)
 wire(b,[(0,6.65),(0,-8.42)],.94,aqua,2.57)
 wire(b,[(-7.,4.46),(7.,4.46)],1.31,gold,1.32)
 wire(b,[(-6.45,4.46),(6.45,4.46)],.62,white,2.4)
 for sign in (-1,1):
  with b.at(scale=(sign,1,1)):
   gem(b,6.17,4.44,2.29,1.14,sun)
   b.blade([(0,-9.3,1.23,1.84,1.3),(4.28,-7.82,1.45,1.68,1.4),(7.19,-5.59,1.13,1.36,1.3),(9.62,-1.22,1.02,.77,.48)],[blueSteel,lake,aqua,silver,snow,arctic[2],silver,blueSteel],3)
   paint(b,[(5.1,-2.1),(10.19,1.1),(11.51,-4.96),(8.92,-3.79)],aqua,z=1.9)
 gem(b,0.,4.46,2.94,1.95,arctic)
 b.cut((0,-8.61,2.2),2.87,arctic,6,a=90)
def bottle(b,c,stone):
 with b.at((0,-.7,0),-24):
  b.box((0,6.4,1.),5.4,4.,2.,brass)
  disk(b,0,-2.,1.,7.3,c)
  b.box((0,9.,1.86),8.,2.9,2.42,[brass,gold,light,gold],.76,.46)
  b.box((0,5.66,1.83),7.,1.71,1.92,[brass,gold,light,white])
  gem(b,0,-1.93,2.11,3.86,stone)
  glisten(b,(3,1.33,3.),.74)
def make(n,ratio=.55):
 b=Bench(ratio)
 # Bezel and three floating catches. Interrupted arcs remain legible at 32px.
 b.spin((0,0,-2.),[(-1.3,13.52),(-.91,14.8),(.18,15.3),(.94,14.59),(1.24,13.94),(1.35,12.98),(1.12,12.72),(1.11,12.55)],[brass,gold,light,gold,brass,onyx,rim],n=92)
 b.disk((0,0,-.71),12.78,.74,night,.31,86)
 b.ring((0,0,-.04),12.71,.32,light,82)
 for j in range(3):
  with b.at(a=j*120+13):
   crescent(b,0,0,16.82,5,82,-1.74,.47,light)
   crescent(b,0,0,17.65,74,107,-1.6,.25,orange)
   b.box((15.79,0,-.68),3.03,1.94,1.11,gold)
   b.cut((15.64,0,.04),1.01,sun,6)
 if n==1:
  with b.at((-1.4,0.,0),-13):
   wire(b,[(-5,-10),(-5,9.95)],.82,gold,1.72)
   paint(b,[(-5.22,8.3),(-1.,9.),(4.,7.),(10.34,7.19),(7.22,3.),(10.5,.4),(4.,-1.04),(-.1,1.),(-5.4,0.)],scarlet)
   with b.at((.7,4.,1.83)):b.plate(star(3.1,.26),.37,.55,light)
   wave(b,1.72,-3.72,12.74,.85,white,1.76,.59)
   wave(b,2.,-6.46,9.81,.71,turq,1.36,.56)
   gem(b,-5,9.,2.,1.29,sun)
 elif n==2:anchor(b)
 elif n==3:
  with b.at(a=-25):
   b.box((0.,0,1.),11.43,18.97,3.94,[brass,ash,silver,lake],2.62,.83)
   for j in (-1,1):
    b.box((0,8.63*j,3.),13.,2.04,2.24,[brass,gold,light,gold],.99,.41)
    for k in range(6):b.box((5.92*j,-5.87+k*2.32,1.83),2.84,1.31,2.07,[ash,blueSteel,silver,silver])
   b.box((0,0,3.14),7.7,13.35,1.32,royal,1.6)
   b.box((0,0,3.88),5.65,12.23,1.15,aqua,2.)
   b.plate(star(5.14,.365,6),4.9,.98,white,.19)
   gem(b,0,0,5.53,1.95,arctic)
 elif n==4:
  leaf(b,(-2.,1.,1.),(-10.,7.7,1.1),3.26,emerald)
  leaf(b,(2.,.4,1.),(9.93,6.4,1.22),3.06,pine)
  p=loop([(0.,11.),(4.4,4.6),(7.6,-2.85),(5.6,-8.),(0.,-10.4),(-5.6,-8.),(-7.6,-2.85),(-4.4,4.6)],3)
  paint(b,p,honey,z=2.11)
  b.cut((0,-2.75,3.),6.29,sun,11,oval=1.09)
  glisten(b,(-3.9,-.11,5.3),1.51)
 elif n==5:
  p=loop([(-3.,5.7),(-6.,10.35),(0,9.),(5.8,10.35),(3,5.7),(8.8,-3.5),(7.8,-8.),(0,-9.6),(-7.8,-8.),(-8.8,-3.5)],3)
  paint(b,p,cream,z=.94)
  wire(b,[(-4.2,5.3),(4.2,5.3)],1.21,brass,2.58)
  gem(b,3.7,5.3,3.16,1.43,sun)
  b.cut((0,-1.65,2.2),5.,arctic,6,a=90)
  for j in (-1,1):b.cut((4.35*j,-4.45,2.29),2.57,[silver,pearl,white,aqua],4,a=90)
  wave(b,0.,-6.55,11.,.65,lake,3.11,.51)
 elif n==6:
  wave(b,.6,-5.9,18.,1.,turq,1.85,.92)
  wave(b,-.6,-9.,11.,.82,aqua,1.55,.65)
  with b.at((0.,2.,0.),-16):
   paint(b,[(-3.4,4.),(3.4,4.),(4.82,.31),(8.2,-2.8),(7.3,-6.),(-7.3,-6.),(-8.2,-2.8),(-4.82,.31)],scarlet,z=1.94)
   b.box((0,-.54,2.84),10.21,2.21,.92,white)
   disk(b,0,5.17,1.33,3.84,gold)
   gem(b,0.,5.17,2.34,2.72,ruby)
   glisten(b,(1.34,6.41,3.7),.91)
 elif n==7:
  with b.at(a=-31):
   paint(b,[(-5.,8.7),(5.,8.7),(4.,.3),(.72,-11.4),(-.72,-11.4),(-4.,.3)],silver,z=1.84)
   b.plate([(-2.33,7.1),(2.33,7.1),(0,-9.)],2.88,1.3,blueSteel)
   b.box((0,8.51,2.63),12.,3.31,2.31,[brass,gold,light,gold],.81)
   gem(b,0,3.34,3.34,2.,sun)
   for s in (-1,1):wire(b,[(s*4,-8),(s*7,-5),(s*5,-3),(s*9,1)],.54,orange,1.05)
 elif n==8:
  with b.at(a=-38):
   wire(b,[(2,-10),(2,3),(.2,7),(-3,8.34),(-6.12,7.),(-7.24,4.15)],2.07,silver,2.,3)
   wire(b,[(2,-8.2),(2,-1.3)],2.04,scarlet,2.03)
   for y in [-8.44,-1.53]:wire(b,[(2,y-.63),(2,y+.63)],2.15,gold,2.1)
   b.plate([(-10,3.),(-7.,5.),(-5.,4.),(-4.,.68),(-7.,1.74),(-8.,1.11)],2.84,2.5,silver)
   gem(b,2.,3.,3.72,1.54,ruby)
 elif n==9:
  for j in (-1,1):b.box((7.1*j,-1.,1.1),3.,14.5,2.3,[brass,gold,light,gold])
  b.box((0,5.,1.3),19.11,2.9,2.26,[brass,gold,light,honey])
  b.box((0,-.13,1.21),10.8,7.,1.18,royal)
  for y in (.6,-1.8):b.box((0,y,2.1),10.6,.94,.67,aqua)
  for k in range(2):wave(b,0.,-5.-3*k,17.-3*k,1.37,turq if k else silver,2.3,.94)
  wheel(b,0.,6.,3.,4.1)
 elif n==10:
  b.disk((0,-5.4,1.5),4.2,2.83,light,.62)
  paint(b,[(-4.,3.),(4.,3.),(3.,-3.),(5.,-7.),(0,-9.46),(-5.,-7.),(-3.,-3.)],turq,z=2.8)
  p=loop([(-10.78,.48),(-7.,6.48),(0,9.5),(7.,6.48),(10.78,.48),(6.8,-1.99),(0,-.37),(-6.8,-1.99)],4)
  paint(b,p,vio,z=3.74)
  gem(b,0,4.,4.83,2.82,pink)
  for j in (-1.,1.):b.pearl((j*5.9,2.,4.93),1.15,white)
  glisten(b,(6.84,-5.8,2.71),1.54)
 elif n==11:
  with b.at(a=-32):
   for j in range(4):
    with b.at((0,6.6-j*4.8,1.1-.041*j)):
     if j%2:b.ring((0,0,.72),2.18,.91,light,n=24,oval=1.52)
     else:b.ring((0,0,1.1),2.02,.94,silver,n=24,oval=1.7)
   wire(b,[(-.86,9.),(-3.2,7.),(-6.59,6.)],.89,cream,2.1)
   gem(b,-6.22,5.8,2.46,2.51,arctic)
   gem(b,0,-7.82,2.42,2.43,sun)
  glisten(b,(4.,5.28,3.29),1.41)
 elif n==12:
  with b.at(a=29):
   for j in range(5):
    y=-7.72+j*2.95
    w=2.18+j*1.07
    b.pearl((.23*j,y,1.28),w,[pearl,cream,coral,white,cream][j],18,10,.58)
    with b.at((.23*j,y,1.37),0,(w,w*.83,1.)):
     crescent(b,0,0,.945,168,345,.57,.105,gold)
   for j in range(6):
    with b.at((.94,4.,2.),j*50-61):
     b.blade([(4.,0,.0,1.44,1.),(8.69,0.,.4,.021,.38)],[coral,white,pink[6],light,pearl,scarlet,white,pearl])
   wire(b,[(5.,-3.),(7.6,2.),(5.,7.1),(.9,8.13),(-2.3,6.38),(-2.51,3.13),(.05,1.96),(2.1,3.75)],.65,gold,5.67,5)
   gem(b,1.87,4.,5.99,1.76,pink)
   glisten(b,(-3.78,-1.65,3.13),1.22)
 elif n==13:
  with b.at(a=33):
   paint(b,[(-1.8,6.),(1.8,6.),(1.31,-6.),(0,-11.6),(-1.31,-6.)],aqua,z=1.12)
   for k in range(3):wire(b,[(-2.4,-1.3*k),(2.4,-1.3*k)],.46,light,2.41)
   b.box((0,6.36,1.78),13.,4.01,2.06,[brass,gold,light,gold])
   gem(b,0,6.36,3.13,3.78,arctic)
  for angle in (13.,-15.,-47.):
   with b.at(a=angle):
    b.plate([(5.,0.),(8.,-1.1),(11.4,0.),(8.,1.1)],1.,1.,aqua)
 elif n==14:
  with b.at(a=-38):
   with b.at((0,-2.,0.)):haft(b,18.,rust,1.16)
   b.box((0,5.4,1.65),15.6,6.91,3.19,[brass,ash,silver,royal],1.62,.52)
   for j in (-1.,1.):
    b.box((6.87*j,5.4,2.1),3.08,8.31,3.12,[brass,gold,light,gold],.85)
    b.box((4.42*j,5.4,2.41),1.19,7.54,2.32,turq)
   gem(b,0,5.41,3.66,2.77,sun)
  for radius in (8.3,11.28):crescent(b,0,0,radius,128,187,1.3,.48,aqua)
 elif n==15:
  with b.at(a=-34):
   b.ring((0,6.07,1.6),4.44,1.5,light,n=44)
   b.ring((0,6.07,1.93),3.99,.75,orange,n=44)
   wire(b,[(0,2.),(0,-10.5)],1.42,light,1.19)
   for j in range(2):b.box((1.6,-5.62-j*3.54,1.58),6.,2.31,1.99,gold)
   gem(b,0,6.07,2.,2.81,jade)
  wave(b,4.64,-5.71,11.4,.86,turq,3.05,.69)
  wave(b,5.31,-8.22,8.1,.72,silver,3.12,.54)
 elif n==16:
  with b.at(a=23):
   paint(b,[(-4.,9.),(3.28,9.),(3.2,-4.35),(1.19,-6.7),(-3.6,-5.7)],white,metal=silver,z=1.74)
   b.box((-.2,7.42,2.96),7.41,3.44,1.46,silver)
   b.box((-.2,.88,3.),6.74,4.19,1.64,lake)
   b.plate(star(2.31,.39),4.1,.6,white)
   for x,y,r in [(-3,-7.7,1.12),(-5,-6.3,.7),(3.4,-5.9,.71),(0,-8.96,1.54),(5.31,-7.26,1.4),(7.3,-3.8,.78),(-4.,-9.84,.8)]:
    b.cut((x,y,2.),r,[pearl,white,silver,aqua],5)
  glisten(b,(6.41,4.61,3.41),1.73)
 elif n==17:
  with b.at(a=-36):
   paint(b,[(-1.,-10.2),(-3.,-3.4),(-7.92,2.74),(-6.,7.),(0.,8.37),(6.,7.),(7.92,2.74),(3.,-3.4),(1.,-10.2)],rust)
   for j in (-1.,1.):
    wire(b,[(j*1.79,4.3),(4.64*j,10.)],1.06,brass,1.33)
   for j in range(3):
    wire(b,[(-6.21+j,5.03-2.62*j),(0,4.24-2.62*j),(6.21-j,5.03-2.62*j)],.56,light,2.22)
   b.box((0.,-6.23,2.4),4.,2.71,1.43,gold)
   gem(b,.0,.31,2.67,2.78,ruby)
  leaf(b,(.39,-7.,1.),(9.76,-4.,1.),2.54,orange)
 elif n==18:
  with b.at(a=-38):
   wire(b,[(0,-10.44),(0,10.24)],2.56,emerald,1.29)
   for y in (-8.,-3.52,7.73):
    b.box((0,y,2.63),5.83,1.2,2.,[brass,gold,light,light],.52)
   for y in (-.91,2.52,5.56):
    b.disk((0.,y,3.72),1.01,.53,onyx,.18,23)
    b.ring((0.,y,3.69),1.02,.174,light,n=26)
   wire(b,[(2,6.),(7.,7.),(6.,3.8),(8.36,1.6)],.49,coral,1.56,3)
   gem(b,8.,1.35,1.89,1.45,ruby)
  leaf(b,(-6.,-3.,1.),(-7.61,7.14,1.),2.21,pine)
  leaf(b,(-6.,-1.,1.),(-11.,3.6,1.),1.54,emerald)
 elif n==19:
  for x,y in [(-6.37,-1.14),(0.,.92),(6.37,-1.14)]:
   with b.at((x,y,0)):
    paint(b,[(-2.51,5.),(0.,9.),(2.51,5.),(2.51,-7.01),(-2.51,-7.01)],blueSteel,metal=silver,z=1.32)
    wire(b,[(-1.96,4.45),(0.,7.7),(1.96,4.45)],.79,snow,2.74)
  for y in (-4.54,1.42):b.box((0,y,2.8),20.11,2.79,1.77,[brass,gold,light,silver])
  gem(b,0,-.82,4.,2.79,arctic)
  glisten(b,(7.74,-.74,4.74),1.31)
 elif n==20:
  with b.at(a=-37):
   wire(b,[(0,-7.27),(0,5.12)],2.21,silver,2.)
   wire(b,[(0,-5.72),(0,4.13)],.68,ash,4.)
   disk(b,0,-7.,3.41,3.83,gold)
   b.cut((0,-7.,4.66),2.19,ruby,n=6)
   paint(b,[(-1.81,10.79),(-1.77,7.11),(2.21,5.97),(4.41,8.31),(3.8,11.),(6.19,9.),(6.73,6.),(3.67,2.),(-2.78,2.),(-5.84,5.),(-4.38,9.)],ash,metal=gold,z=4.15)
   wire(b,[(-4.,6.),(-1.9,3.82),(2.,3.53),(4.28,5.58)],.59,white,5.32)
  glisten(b,(6.77,5.85,5.3),1.29)
 elif n==21:
  # Echo stone suspended across a pair of tuned bronze resonators.
  for j in (-1,1):
   a=0 if j==1 else 180
   for k in range(2):
    crescent(b,0.,0.,8.19+2.68*k,a-42.,a+47.,1.67,.79-.22*k,[turq,light][k])
   gem(b,0,9.41*j,1.84,1.42,sun)
  with b.at(a=-16):
   paint(b,[(-5.36,-2.),(-3.3,4.),(.6,8.34),(5.92,2.),(4.68,-3.95),(-.59,-7.99)],royal,metal=silver)
   b.cut((0.,0.,2.17),4.53,violet,n=6,h=1.91,a=17.,oval=1.26)
   wire(b,[(-2.92,-.45),(-.36,3.),(.56,.66),(2.36,1.06)],.39,snow,4.22)
  glisten(b,(-3.14,5.82,4.52),1.47)
 elif n==22:
  b.box((0.,-3.,1.06),19.,5.7,2.7,[brass,ash,silver,ash],2.37)
  for j in (-1.,1.):
   b.box((9.*j,-3.,1.39),3.17,8.72,3.67,[bronze,copper,gold,gold],1.16,.39)
   b.box((7.35*j,-3.,2.02),1.61,6.,2.65,silver)
  disk(b,0.,-.68,2.46,6.,brass)
  with b.at((0,2.28,3.31),-22):
   for j in range(5):
    with b.at(a=j*72.):
     b.bar((.82,0,1.),(6.71,0,1.),.95,light)
     b.pearl((7.81,0,1.26),1.45,coral)
   b.ring((0,0,1.),7.55,1.33,scarlet,n=49)
   b.ring((0,0,1.92),7.11,.37,ember,n=51)
   gem(b,0,0,1.52,3.05,sun)
  for i in range(3):
   x=(i-1)*3.69
   paint(b,[(x,-6.97),(x-1.,-8.9),(x,-10.88),(x+1.,-8.95)],turq,metal=turq,gap=.28,trim=.12)
 elif n==23:
  with b.at(a=37):
   with b.at((0,-1.12,0.)):haft(b,19.,copper,1.24)
   # Two hooked steel tines, emerald in the socket.
   paint(b,[(-10.71,1.28),(-8.44,5.92),(-4.52,7.85),(0.,8.23),(5.72,7.),(9.32,4.34),(11.,.95),(6.21,3.42),(.2,4.67),(-5.72,3.95)],aqua,metal=silver,z=2.7,gap=.49)
   b.box((0,6.,2.65),5.42,7.25,2.78,[brass,gold,light,gold],.92)
   gem(b,0.,6.,4.01,2.57,jade)
  b.cut((-6.,-3.47,1.72),3.92,jade,n=5,h=2.32,a=-24.,oval=1.16)
  b.cut((-1.98,-7.7,1.41),2.33,jade,n=5,h=1.52)
  glisten(b,(-8.3,-1.13,3.56),1.85)
 elif n==24:
  for j in range(5):
   with b.at((0,-.42,1.33),72*j+18):
    leaf(b,(0.,0.,-.15),(11.61,0.,-.15),2.61,pine)
    with b.at(a=31.):
     b.pearl((5.,0.,.39),3.9,[vio,scarlet,orchid,coral,orchid][j],19,10,.56)
     crescent(b,5.,0.,3.51,-93,93,1.01,.39,light)
     wire(b,[(2.22,-.71),(6.2,0.),(2.22,.71)],.47,white,2.47)
     b.pearl((10.4,-.89,2.73),1.28,yellow)
     b.pearl((11.42,1.01,2.73),.62,coral)
  gem(b,0.,-.42,3.72,4.1,sun)
  glisten(b,(-1.57,1.25,5.63),1.28)
 elif n==25:
  with b.at(a=18):
   b.ring((0.,9.18,1.58),2.99,.86,light,n=26)
   b.box((0,7.88,1.87),6.,2.49,2.1,brass)
   disk(b,0.,-.97,1.69,9.29,royal)
   for j in range(11):
    with b.at((0,-.97,2.95),j*20.):
     b.bar((6.68,0,.0),(8.24,0,.0),.37,light if j%2==0 else aqua)
   for k in range(2):wave(b,0.,-3.8-k*2.65,13.-k*3.,.89,[turq,aqua][k],3.01,.78)
   paint(b,[(-1.16,-.57),(.38,-1.86),(5.,4.89)],coral,z=3.74,gap=.31)
   gem(b,0.,-.91,4.37,1.94,sun)
  glisten(b,(-6.37,4.51,3.57),1.63)
 elif n==26:
  with b.at(a=-42):
   # Pearl teeth welded separately on the long side of a gypsum saw.
   paint(b,[(-3.,10.5),(.66,10.46),(3.36,-5.54),(-3.,-5.41)],aqua,metal=silver,z=1.25)
   for j in range(7):
    with b.at((.3+j*.36,8.73-j*1.97,1.84)):
     b.plate([(0,1.),(3,-.43),(.04,-1.)],0,1.3,[ash,silver,white,white],.14)
   wire(b,[(-1.64,8.),(-1.64,-4.7)],.37,snow,2.43)
   b.box((0,-5.83,2.15),10.63,3.55,2.62,[brass,gold,light,gold])
   wire(b,[(-3.87,-5.9),(-4.01,-10.03),(3.26,-10.15),(3.91,-6.23)],1.26,copper,2.05,3)
   wire(b,[(-3.8,-10.4),(3.08,-10.48)],.64,light,2.88)
   gem(b,0.,-5.83,3.49,1.87,jade)
  glisten(b,(-6.49,4.33,2.91),2.35)
 elif n==27:
  with b.at(a=-21):
   for k in range(3):
    wave(b,1.27,-2.56-k*2.52,17.21-k*2.91,1.,[royal,turq,aqua][k],.32,.64)
   b.ring((-.97,7.56,2.),3.28,1.21,light,n=38)
   b.ring((-.97,7.56,2.85),3.01,.48,ember,n=38)
   bend=[(-.97,4.1),(-.88,-3.22),(-.23,-6.91),(1.75,-8.33),(5.1,-7.91),(7.17,-5.44),(7.1,-1.51)]
   wire(b,bend,1.52,silver,2.17,4)
   wire(b,bend,.58,snow,3.54,4)
   paint(b,[(4.78,-3.52),(6.3,4.84),(9.85,-2.96)],light,z=3.44,gap=.42)
   for j in range(3):b.box((-.93,3.28-j*1.44,3.75),4.13,.99,1.03,copper)
  wire(b,[(-3.,5.),(-6.2,1.44),(-7.43,-2.81),(-6.41,-7.)],.89,orange,2.,4)
 elif n==28:
  for i in (-1,1):
   for j in range(2):
    wire(b,[(i*5.03,5.22),(i*10.45,6.37-j*3.53)],.69 if j==0 else .43,yellow,2.38)
  paint(b,[(-5.53,-7.41),(-2.92,3.61),(2.84,3.61),(5.53,-7.41)],white,z=1.17)
  paint(b,[(-4.53,-4.26),(-4.,-1.91),(3.03,1.05),(4.14,-1.19)],scarlet,metal=coral,z=2.39,gap=.24)
  b.box((.0,5.19,2.08),7.1,5.59,3.11,[brass,light,yellow,turq])
  b.box((.0,2.56,2.96),10.61,1.86,1.59,gold)
  paint(b,[(-5.37,7.4),(0.,11.76),(5.37,7.4)],scarlet,z=2.86,gap=.38)
  gem(b,0.,5.32,3.72,2.17,sun)
  glisten(b,(0.,5.33,5.42),2.1)
  for k,c in enumerate([aqua,royal]):wave(b,0.,-6.74-2.61*k,17.-k*5,.96,c,3.58,.83)
 elif n==29:
  # Swept petals surround a glass hub, reversing direction together.
  b.ring((0,0,1.),9.55,.83,light,n=57)
  for k in range(6):
   with b.at(a=60*k):
    paint(b,[(1.98,0.),(4.13,-3.44),(8.,-3.44),(10.81,-1.33),(10.39,2.08),(7.65,.54),(6.4,1.44),(4.,2.37)],turq if k%2==0 else royal,z=1.97,trim=.13,gap=.47)
    b.pearl((9.61,0.,2.74),.76,snow)
    wire(b,[(4.,-.84),(6.44,-2.07),(8.02,-1.66)],.31,white,2.91,3)
  gem(b,0.,0.,3.08,3.72,sun)
  glisten(b,(-1.,.64,4.72),1.74)
 elif n==30:
  b.ring((0,7.91,1.02),3.43,.92,light,34)
  b.pearl((0.,-.91,1.11),5.96,lake,19,12,.73)
  for j in (-1.,1.):
   wire(b,[(4.82*j,6.02),(6.84*j,3.16),(7.42*j,-2.9),(4.72*j,-7.85)],1.,gold,1.75,4)
   wire(b,[(3.36*j,4.14),(4.12*j,-1.37),(3.52*j,-7.21)],.57,turq,5.48,3)
   b.box((.0,6.33*j-1.42,3.76),12.94,2.83,3.,[brass,gold,light,gold],1.,.39)
  b.box((0.,-9.38,3.61),9.38,2.12,2.3,scarlet)
  b.box((0.,6.53,3.72),8.49,2.24,2.34,coral)
  paint(b,[(-.87,3.81),(2.92,-1.61),(2.47,-4.68),(.38,-6.2),(-2.64,-5.02),(-3.51,-2.66),(-1.99,-.93)],orange,z=5.51)
  gem(b,0.,-3.36,6.29,2.01,sun)
  glisten(b,(2.35,1.74,6.63),1.36)
 elif n==31:
  # A stitched leather water skin with one droplet cut into the face.
  with b.at(a=-22):
   wire(b,[(-1.2,7.51),(-6.58,5.17),(-9.4,-2.48),(-7.61,-6.)],.72,light,1.13,5)
   paint(b,[(-3.,6.72),(3.,6.72),(3.62,3.39),(6.41,.73),(7.39,-3.39),(5.23,-7.46),(0.,-9.92),(-5.23,-7.46),(-7.39,-3.39),(-6.41,.73),(-3.62,3.39)],rust,gap=.75,depth=2.53)
   b.box((0.,8.05,1.49),4.74,5.,2.94,[bronze,honey,light,honey],1.)
   for k in range(2):b.box((0,6.55+2.19*k,2.74),6.89,1.6,1.69,[brass,gold,light,gold],.48)
   for j in range(9):
    with b.at((0.,-2.72,2.75),j*23+182):
     b.box((5.81,0,.0),.31,1.31,.57,cream)
   paint(b,[(0.,4.01),(3.03,-.95),(3.41,-3.41),(1.94,-5.27),(.06,-6.05),(-2.57,-5.14),(-3.64,-2.05)],turq,metal=light,z=3.27)
   gem(b,0.,-2.64,4.21,2.85,arctic)
 elif n==32:
  # Coralline shears. Offset the two cutting edges in Z.
  for j in (-1.,1.):
   with b.at(a=31*j):
    b.ring((0.,-7.3,1.28),3.17,1.21,scarlet,n=31,oval=1.15)
    b.ring((0.,-7.3,2.),3.36,.4,light,n=29,oval=1.08)
    wire(b,[(0.,-4.42),(0.,2.67)],1.32,gold,1.38+j*.18)
    paint(b,[(-1.64,1.),(-1.46,7.4),(1.59,11.93),(.92,7.56),(1.72,1.)],aqua,metal=silver,z=2.+.39*j,gap=.3)
  gem(b,0.,0.,3.13,2.19,pink)
  wire(b,[(.3,5.),(.1,11.05)],1.02,coral,1.14)
  wire(b,[(.0,6.1),(2.,8.),(2.42,9.55)],.69,coral,1.16)
  glisten(b,(6.46,8.08,3.28),1.25)
 elif n==33:
  with b.at(a=10):
   for j in (1,2):
    with b.at((j*1.32-2.44,-j*2.12+2.26,j*1.12),45):
     b.box((0.,0.,1.1),14.65,14.65,2.,[brass,copper,light,lake],1.47,.53)
     b.box((0.,0.,2.24),12.23,12.23,.97,royal if j==1 else pine,1.21,.23)
     for k in range(4):
      with b.at(a=k*90):b.pearl((5.,5.,2.74),.78,light,n=10)
   paint(b,[(1.61,5.91),(-4.6,-2.36),(-1.28,-2.61),(-2.4,-8.24),(4.2,-.37),(.96,-.29)],orange,metal=light,z=5.36,gap=.32)
   wire(b,[(-8.32,6.1),(-5.44,3.1),(-4.97,5.44),(-2.96,4.28)],.47,turq,4.21)
   glisten(b,(5.87,3.67,5.14),1.62)
 elif n==34:
  with b.at(a=-29):
   paint(b,[(-2.05,5.),(2.05,5.),(1.54,-5.4),(0.,-11.06),(-1.67,-5.57)],aqua,metal=silver,z=2.,gap=.47)
   for j in range(4):
    y=3.76-j*2.35
    wire(b,[(-2.,y),(.0,y-.36),(1.74,y-1.59)],.5,white,3.19,3)
   b.box((0,6.,2.29),6.69,6.31,3.49,[brass,gold,light,gold],1.26)
   b.box((0,8.84,3.43),10.73,3.01,2.72,[blueSteel,lake,silver,silver],1.09)
   gem(b,0,5.48,4.01,2.58,arctic)
   wire(b,[(-8.64,-3.34),(-5.35,-6.18),(-7.3,-8.1),(-2.77,-7.68)],.6,turq)
   wire(b,[(9.81,-4.64),(5.7,-4.07),(3.97,-7.01),(2.41,-8.91)],.61,turq)
  glisten(b,(.18,-7.73,3.46),1.37)
 elif n==35:
  wire(b,[(-4.62,.2),(-8.87,2.09),(-9.47,5.),(-6.62,6.49),(-3.62,3.34)],1.23,light,1.29,4)
  paint(b,[(4.,-.54),(7.81,.96),(8.17,6.92),(11.,6.49),(11.,.35),(4.,-4.72)],turq,z=1.,gap=.46)
  disk(b,.0,-1.32,1.84,7.11,scarlet)
  b.box((0.,5.27,2.91),9.41,2.75,2.02,gold)
  gem(b,.0,7.67,3.33,2.07,sun)
  wave(b,0.,-3.,10.81,1.37,aqua,3.,.91)
  wave(b,0.,1.,9.94,1.19,white,3.,.71)
  for j in range(3):
   with b.at((-1.+j*3.21,-9.11,.9),0,.64):
    paint(b,[(.0,2.37),(1.73,-.21),(.0,-2.56),(-1.73,-.31)],turq,gap=.32)
  glisten(b,(8.65,5.38,3.87),1.19)
 elif n==36:
  # A burnished sheave, wound green cord and steel lifting hook.
  with b.at((.1,.3,0),-14):
   wire(b,[(-8.,-5.81),(-8.,3.41),(-5.55,7.28),(-.42,9.77),(4.62,8.69),(7.61,5.),(7.81,-4.33)],1.07,turq,1.07,5)
   wire(b,[(-7.94,-4.9),(-7.94,1.77)],.42,white,2.01)
   for x in (-8.,7.77):
    b.box((x,-4.55,1.5),3.26,1.65,2.14,gold)
   disk(b,0.,2.21,1.73,6.6,pine)
   b.ring((0.,2.21,2.56),4.41,.79,light)
   paint(b,[(-2.35,2.66),(2.45,2.66),(1.13,-6.24),(-1.,-6.24)],copper,z=3.,gap=.44)
   gem(b,0.,2.21,3.94,2.89,jade)
   wire(b,[(0.,-5.2),(.59,-6.81),(2.18,-8.62),(1.94,-10.51),(-1.43,-10.72),(-2.69,-9.17),(-2.48,-7.52)],1.05,silver,2.59,4)
   glisten(b,(5.7,5.93,3.07),1.62)
 elif n==37:
  with b.at(a=-24):
   wire(b,[(-3.53,9.86),(-3.53,-.5),(-2.73,-2.01),(0.,-3.25),(2.73,-2.01),(3.53,-.5),(3.53,9.86)],1.37,gold,1.69,4)
   for j in (-1,1):
    x=3.5*j
    b.box((x,5.61,2.31),2.87,9.42,1.91,[brass,silver,white,orchid],.91,.27)
    b.cut((x,9.54,3.44),1.87,violet,6,a=30)
    crescent(b,x+j*1.6,6.,2.46,-48+(90-90*j),48+(90-90*j),1.61,.58,orchid)
    crescent(b,x+j*1.6,6.,4.46,-38+(90-90*j),38+(90-90*j),1.21,.49,light)
   wire(b,[(0.,-3.04),(0.,-10.13)],1.39,gold,1.9)
   b.box((0,-8.,2.36),3.52,5.07,1.76,vio)
   gem(b,0,-3.,2.85,2.74,violet)
   glisten(b,(-.32,5.24,2.84),1.67)
 elif n==38:
  with b.at(a=-34):
   paint(b,[(-4.6,7.),(4.6,7.),(2.38,-3.81),(.46,-11.92),(-2.32,-5.01)],cream,metal=brass,z=1.3,gap=.65)
   b.blade([(0.,6.,2.1,3.13,1.47),(-.62,-2.4,2.46,1.74,1.07),(.23,-10.67,1.66,.17,.04)],[cream,pearl,white,cream,copper,light,white,cream])
   for j in (-1,1):b.pearl((2.72*j,7.13,2.49),3.53,pearl,24,12)
   b.box((0.,3.66,3.11),9.2,3.33,2.,[bronze,rust,copper,gold],.91,.31)
   for y in (2.12,4.87):wire(b,[(-4.,y),(4.,y)],.48,light,4.01)
   gem(b,0.,3.47,4.21,2.34,ruby)
   wire(b,[(3.23,-1.2),(6.4,-4.2),(7.11,-2.69),(9.7,-6.04)],.54,orange,1.56)
   wire(b,[(-3.7,-1.),(-5.31,-4.9),(-6.84,-3.83),(-7.61,-7.11)],.59,light,1.71)
 elif n==39:
  with b.at((.11,-1.03,0),-38):
   haft(b,18.91,blueSteel,1.35)
   b.box((0.,.13,1.86),1.61,9.91,1.64,turq,.63)
   paint(b,[(-10.37,1.69),(-7.69,7.16),(-3.37,9.02),(4.41,8.65),(9.58,9.5),(10.33,4.14),(4.21,5.62),(-3.04,5.78)],aqua,metal=silver,z=2.38,gap=.61)
   wire(b,[(-9.65,2.6),(-7.,6.71),(-3.02,7.9),(3.,7.4)],.44,snow,3.17,3)
   gem(b,0,7.03,3.37,2.32,arctic)
   for j in range(3):
    with b.at((j*2.3+4.,.24-j*.77,.31),-16):
     b.cut((0.,0.,2.24),1.42-j*.24,arctic,5,oval=1.66)
  glisten(b,(-7.9,-1.,1.63),1.72)
 elif n==40:
  with b.at(a=16):
   # A survey stake, a pennant with striped sight and three elevation marks.
   wire(b,[(-3.45,-10.12),(-3.45,9.64)],1.12,silver,1.95)
   b.bar((-3.45,-8.31,1.95),(-3.45,-11.5,1.95),1.29,gold,r2=.09)
   paint(b,[(-3.6,8.93),(2.01,7.87),(11.,3.31),(1.19,.37),(-3.6,.03)],orange,z=2.17,gap=.45)
   paint(b,[(-3.73,8.91),(-.37,8.61),(2.8,.96),(-.4,.4)],white,z=2.78,gap=.38)
   gem(b,-3.52,9.86,2.12,1.79,ruby)
   for j in range(3):
    wire(b,[(.38+j*1.2,-8.94+2.7*j),(3.54+j*1.39,-7.49+2.74*j),(6.62+j*.94,-8.31+2.78*j)],.75,[turq,aqua,white][j],1.53,3)
   glisten(b,(-7.3,3.75,2.),1.46)
 elif n==41:
  wheel(b,0,0,1.74,10.27,honey)
  b.ring((0,0,2.12),6.37,.58,turq,47)
  b.plate(star(7.08,.35,4,22.5),2.5,1.,[brass,gold,light,white],.27)
  gem(b,0,0,3.46,3.66,arctic)
  glisten(b,(4.63,6.48,2.37),1.75)
 elif n==42:
  with b.at(a=-32):
   for j in (-1,1):
    y=3.61*j
    b.box((-.92*j,y,1.),16.16,6.57,2.31,[coal,rust,honey,copper],.91,.43)
    b.box((-.92*j,y,2.27),14.47,5.13,1.,[gold,orange,rust,scarlet],.81,.29)
    for k in (-1,1):
     x=-.92*j+6.04*k
     b.pearl((x,y,2.74),.77,light,12,7)
   for j in (-1,1):b.box((j*4.61,.0,2.54),1.68,15.72,1.62,[brass,silver,white,silver],.63)
   paint(b,[(0.,6.25),(4.06,3.86),(4.02,-.96),(2.78,-4.13),(0.,-6.31),(-3.18,-3.73),(-4.51,-.74),(-4.31,3.62)],pine,metal=gold,z=3.38)
   paint(b,[(0.,4.86),(2.6,.18),(0.,-4.12),(-2.81,.06)],turq,metal=silver,z=4.28,gap=.61)
   for j in (-1,1):
    wave(b,.0,j*9.16,9.68,.73,orange,1.81,.61)
 elif n==43:
  with b.at(a=14):
   paint(b,loop([(-4.,5.81),(.0,5.92),(4.,5.81),(8.31,-2.6),(6.03,-8.26),(-.11,-9.24),(-7.51,-7.49),(-8.1,-2.86)],3),cream,z=1.43)
   paint(b,[(-4.04,5.63),(-6.44,9.42),(-2.1,8.63),(.33,11.14),(3.26,8.77),(5.72,9.34),(3.87,5.55)],white,z=1.68,gap=.3)
   for y in (4.41,5.78):wire(b,[(-4.4,y),(0.,y-.39),(4.22,y)],.84,copper,2.39,3)
   wire(b,[(4.,5.),(7.38,4.52),(8.91,5.08),(8.2,6.8),(6.46,6.67),(4.4,5.2),(6.21,2.11)],.61,rust,2.52,4)
   with b.at((.0,-2.21,3.08)):
    b.plate(star(5.81,.53,6),.0,1.02,[blueSteel,lake,silver,lake],.25)
    for i in range(3):
     v=polar(4.78,i*60)
     wire(b,[(-v.x,-v.y),(v.x,v.y)],.58,snow,1.04)
    gem(b,0.,0.,1.42,1.73,arctic)
   b.cut((-7.31,2.46,2.12),1.6,arctic,5)
   glisten(b,(-8.81,-3.53,3.31),1.48)
 elif n==44:
  with b.at((0,2.,0),-12):
   wire(b,[(2.,-.21),(3.42,-6.89),(1.15,-8.24),(-2.43,-7.83),(-5.87,-8.34)],1.,gold,1.,5)
   for j in range(-3,4):
    x=j*1.77
    b.box((x,1.,2.11),2.26,11.34,3.72,[brass,rust,light,copper if j%2 else gold],.93,.28)
    wire(b,[(x+.41,-3.64),(x-.61,5.79)],.49,light,4.)
   for j in (-1,1):
    x=j*7.66
    b.box((x,1.,2.42),3.31,13.87,4.63,[brass,blueSteel,silver,lake],1.22,.43)
    for y in (-4.,6.):b.pearl((x,y,4.73),.82,white,11)
   b.ring((-6.,-8.49,2.01),2.39,.94,silver,36)
   b.plate(star(5.7,.49,8),4.87,1.,[brass,gold,white,brass],.19)
   gem(b,0.,.0,5.67,3.11,ruby)
   glisten(b,(5.11,-5.82,2.31),1.36)
 elif n==45:
  with b.at(a=-21):
   for j in range(3):
    b.ring((-.31,1.01,1.+.41*j),7.22-2.29*j,1.51,[pine,emerald,turq][j],42,10,oval=1.06)
    crescent(b,-.31,1.01,7.22-2.29*j,23,144,2.42+.41*j,.41,light)
   wire(b,[(.0,1.14),(3.16,-.73),(3.82,-4.),(2.11,-8.02),(-1.67,-9.92),(-3.71,-9.34)],1.16,gold,3.25,5)
   for j in range(5):
    with b.at(a=j*72+6):
     leaf(b,(6.18,.0,2.7),(9.16,5.87,2.81),2.01,emerald)
   gem(b,-.31,1.01,3.94,2.39,sun)
   glisten(b,(-4.,5.82,3.25),1.58)
 elif n==46:
  disk(b,0,0,1.,5.82,blueSteel)
  b.cut((0.,0.,2.27),5.,violet,12,h=1.42)
  b.ring((0.,0.,1.71),9.14,.43,silver,68)
  for j in range(3):
   with b.at(a=120*j-19.):
    crescent(b,0,0,9.41,0,67.,2.24,.91,orchid)
    paint(b,[(10.68,1.67),(9.11,-4.02),(6.43,1.87)],turq,metal=silver,z=2.74,gap=.36)
    b.pearl((0,9.,2.51),1.31,light,13,7)
  b.plate(star(6.65,.23,4),3.73,.82,[blueSteel,silver,white,snow],.13)
  gem(b,0.,.0,4.47,1.96,arctic)
 elif n==47:
  with b.at(a=6):
   paint(b,[(0.,10.86),(10.6,-7.21),(-10.6,-7.21)],vio,metal=light,z=1.27,gap=.62)
   for pts,c in [([(0.,9.42),(-9.27,-6.43),(0.,-2.)],aqua),([(0.,9.42),(9.27,-6.43),(0.,-2.)],orchid),([(-9.27,-6.43),(9.27,-6.43),(0.,-2.)],royal)]:
    if area(pts)<0:pts=pts[::-1]
    b.plate(pts,2.48,.88,[lake,silver,c,c],.28)
   wire(b,[(-10.9,2.46),(-3.76,1.41),(-.1,1.89)],.88,snow,3.18)
   for j,c in enumerate([coral,orange,turq]):
    wire(b,[(0.,1.81),(5.,1.71+(1-j)*1.06),(10.,1.34+(1-j)*2.4)],.63,c,3.36)
   glisten(b,(0.,1.56,3.79),1.86)
 elif n==48:
  with b.at(a=7):
   for j in (-1,1):b.box((5.87*j,0.,1.01),5.11,13.03,3.01,[rim,blueSteel,silver,ash],.61,.31)
   for j in (-1,0,1):
    b.box((6.41*j,5.4,1.51),6.72,3.76,2.98,[brass,gold,light,honey],.42)
    b.box((6.41*j,8.01,1.45),3.16,3.42,2.98,[rim,blueSteel,silver,ash],.52)
   for j in range(3):b.box((-2.02+2.02*j,-.73,1.4),1.01,8.,1.76,silver)
   for j in range(3):b.box((0.,2.32-j*2.74,1.62),10.43,1.21,1.92,blueSteel)
   with b.at(a=-49):
    b.box((.0,-1.24,3.21),2.75,17.42,1.74,[brass,gold,light,gold],.87,.31)
    b.box((.0,-8.18,3.93),3.86,7.,2.,[rust,coral,copper,scarlet],1.54,.32)
    gem(b,.0,-9.14,5.22,1.64,ruby)
   gem(b,0.,.0,4.64,3.,sun)
 elif n==49:
  # Dial with a reversing current, two wave crests and an offset needle.
  disk(b,0.,0.,1.01,9.09,lake)
  for j in range(16):
   with b.at(a=22.5*j):
    wire(b,[(5.23 if j%4==0 else 6.86,.0),(8.27,.0)],.48 if j%4==0 else .28,white,2.)
  for j in (-1,1):
   with b.at(a=0 if j==1 else 180):
    crescent(b,.0,.0,10.42,7,137,1.76,.86,turq)
    paint(b,[(-9.,9.18),(-10.58,3.29),(-5.11,6.12)],turq,z=2.49,gap=.49)
    wave(b,-2.17,-3.16,6.81,.68,aqua,2.41,.49)
  with b.at(a=-26):
   for j in (-1,1):
    with b.at(a=0 if j==1 else 180):
     paint(b,[(-2.36,-.03),(0.,10.46),(2.44,.08)],scarlet if j==1 else snow,metal=light,z=3.18,gap=.37)
   gem(b,.0,.0,4.56,2.19,sun)
   glisten(b,(6.,4.,3.04),1.48)
 else:raise ValueError("No tool "+str(n))
 return b
