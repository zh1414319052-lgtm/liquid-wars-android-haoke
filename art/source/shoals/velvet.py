# SPDX-License-Identifier: GPL-3.0-or-later
"""The display case is laid out like the original 6 by 4 contact sheet.
This emits only the background, with no rendered models or shortcuts."""
from roster import *
from PIL import Image
import numpy as np
SW,SH=320,144
def center(i):
 return (i%6-(2 if i>=18 else 2.5))*47.,(1.5-i//6)*34.
def build():
 k=8
 y,x=np.mgrid[0:SH*k,0:SW*k].astype('f')
 x=(x+.5)/k-SW/2;y=SH/2-(y+.5)/k
 rng=np.random.default_rng(2761)
 out=np.zeros((SH*k,SW*k,3),np.float32)
 out+=np.array([5.,15.,30.])
 def light(amount,c):out[:]+=np.asarray(c,np.float32)[None,None,:]*amount[:,:,None]
 light(np.exp(-.28*(x/112.)**2-.45*(y/66.)**2),[7.1,11.1,17.3])
 light(np.exp(-((x+85)/85.)**2-((y-70)/50.)**2),[2.,13.,15.])
 for row in range(4):
  count=5 if row==3 else 6
  v=y-34.*(1.5-row)
  dx=(x+23.5*(count-1)+23.5)%47.-23.5
  r=np.sqrt(dx*dx+v*v)
  avail=abs(x)<23.5*count
  light(np.exp(-.00981*(dx**2+(v-2.)**2))*avail,[15.,19.,23.])
  light(np.exp(-.016*(dx**2+(v+8.)**2))*avail,[-7.,-11.,-15.])
  light(np.exp(-.055*(dx**2+(v+9.)**2))*avail,[-3.,-7.,-8.])
  halfway=(np.abs(np.abs(dx)-23.5)+np.abs(v)*.77)<.65
  light(halfway*(np.abs(x)<23.5*(count-1)),[90.,85.,65.])
 # Fine details in the surround. Leave the centres clear.
 for side in [-1,1]:
  norm=side*x
  ring=np.hypot(norm-231.,y)
  light(np.clip(.91-np.abs(ring-83.3)*6.,.0,1.),[26.,39.,42.])
  light(np.clip(.86-np.abs(ring-81.8)*4.,.0,1.),[12.,18.,24.])
  light((np.abs(ring-82.5)<1.7)*(abs(y%4.-2.)<.095),[96.,71.,34.])
  for sy in [-1,1]:
   xx=x-128.*side;yy=y-52.*sy
   dip=np.sqrt((xx+side*318.)**2+(yy-sy*109.)**2)
   light(np.clip(1.-np.abs(dip-341.)*6.,.0,1.)*(xx*side>4)*(yy*sy>3.),[52.,36.,18.])
 for sign in [-1,1]:
  v=x*sign
  for offset in (118.,124.,130.):
   c=abs(v-offset)+abs(y+51.)*.6
   light(np.clip(.9-(abs(c-(1.58 if offset==124. else .44)))*6.,0,1),[128.,92.,46.])
  light((np.abs(y+51)<.088)*(v>103.)*(v<115.),[76.,65.,50.])
 # Very slight grain keeps the dark gradient clean on 8-bit surfaces.
 light(rng.normal(0,1.,x.shape).astype('f'),[.94,1.14,1.18])
 Image.fromarray(np.uint8(np.clip(out+.5,0,255))).save(GFX/'velvet.webp',quality=95)
if __name__=='__main__':build()
