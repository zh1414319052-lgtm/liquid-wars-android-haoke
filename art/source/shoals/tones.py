#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the Dorian responses of the circuit. No samples or device audio.
The bottom octave is doubled for a phone loudspeaker. Centre speaker safe.
One shot per notice; event coalescing and bus levels belong to audio.gd.
"""
from pathlib import Path
import wave,hashlib
import numpy as np
from scipy.signal import butter,sosfilt
OUT=Path(__file__).resolve().parents[3]/'app/fjord/audio/circuit'
SR=32000
TAU=2*np.pi
def note(n):return 440*2**((n-69)/12)
def sec(d):return np.arange(round(d*SR))/SR
def ring(f,t):return np.sin(TAU*f*t)
def curve(t,a,d):
 return (1-np.exp(-t/a))*np.exp(-t/d)
def air(random,t,lo,hi):
 raw=random.standard_normal(len(t))
 wave=sosfilt(butter(3,[lo,hi],btype="bandpass",fs=SR,output="sos"),raw)
 return wave/max(1e-9,wave.std())
def arc(t,f,g,a=.04):
 # The integral of f0 + (f1-f0)*(1-exp(-t/a)).
 return np.sin(TAU*(g*t+(f-g)*a*(1.-np.exp(-t/a))))
class Patch:
 def __init__(self,n,secs):
  self.rng=np.random.default_rng(144034+n*8021)
  self.y=np.zeros(int(SR*secs))
 def mix(self,when,x,v):
  i=round(when*SR)
  if i>=len(self.y):return
  m=min(len(x),len(self.y)-i)
  self.y[i:i+m]+=v*x[:m]
 def drop(self,at,midi,v,up=1.8,life=.086):
  t=sec(max(.48,8*life))
  f=note(midi)
  x=arc(t,f*.41,f*up,.014)*curve(t,.003,life)
  edge=ring(f*2.024,t)*curve(t,.001,life*.33)
  self.mix(at,x+edge*.173,v)
 def sweep(self,at,f,g,v,d):
  t=sec(d)
  self.mix(at,(arc(t,f,g,d*.35)+.19*arc(t,2*f,2*g,d*.42))*np.sin(t*np.pi/d)**1.43,v)
 def metal(self,at,midi,v,d=.21,soft=.003):
  t=sec(1.52)
  y=0
  for i,(ratio,gain)in enumerate(((1.,1.),(2.012,.369),(2.731,.19),(4.18,.131),(5.712,.056))):
   f=note(midi)*ratio
   if f>11500:continue
   y+=gain*curve(t,soft,d/(1+i*.47))*ring(f,t)
  self.mix(at,y,v)
 def pulse(self,at,midi=38,v=.4,d=.161):
  f=note(midi);t=sec(1.28)
  self.mix(at,(arc(t,4.2*f,f,.024)+.47*arc(t,5.4*f,2*f,.021)+.29*ring(3*f,t))*curve(t,.0034,d),v)
 def crack(self,at,lo,hi,v,d=.074,a=.003):
  t=sec(1.5)
  self.mix(at,air(self.rng,t,lo,hi)*curve(t,a,d),v)
 def roll(self,at,ns,v=.29,spacing=.06,d=.204):
  for i,n in enumerate(ns):
   self.metal(at+spacing*i,n,v*(.86**i),d,.004+.002*i)
 def chime(self,at,count,lo=74,space=.34,v=.131):
  for i in range(count):
   m=int(self.rng.choice([0,2,3,7,9,12,15]))
   self.metal(at+self.rng.random()*space,m+lo,self.rng.uniform(.5,1.)*v,.082+self.rng.random()*.193)
 def write(self,name,peak=.60,head=.003,tail=.100,reverb=.15):
  y=self.y.copy()
  for i,d in enumerate([.052,.096,.159,.243,.348]):
   offset=int(SR*d)
   if offset<len(y):y[offset:]+=self.y[:-offset]*reverb*(.77**i)
  y=sosfilt(butter(2,52.,btype='highpass',fs=SR,output='sos'),y)
  y=sosfilt(butter(3,9200.,fs=SR,output='sos'),y)
  for width,direct in [(int(SR*head),1),(int(SR*tail),-1)]:
   y[::direct][:width]*=np.linspace(0.,1.,width)**2
  y=np.tanh(y*1.12/np.abs(y).max())
  y*=peak/np.abs(y).max()
  raw=np.int16(np.rint(32766*y))
  assert raw[0]==raw[-1]==0 and max(abs(y))<.79
  rms=int(20*np.log10(np.std(y)))
  assert -43<rms<-8,(name,rms)
  with wave.open(str(OUT/(name+'.wav')),'wb')as f:
   f.setparams((1,2,SR,0,'NONE','not compressed'))
   f.writeframes(raw.astype('<i2').tobytes())
  print(name,len(y),round(peak,2),rms,hashlib.sha256(raw.tobytes()).hexdigest()[:16])
def play(n):
 # The two freezes share interval and attack, active gains a rising overtone.
 p=Patch(n,1.56 if n in (4,7,20,21,22) else .94)
 if n==0:
  for i,j in enumerate([62,65,69,74]):p.drop(i*.057,j,.42,1.08+i*.059)
  p.roll(.143,[77,81,86],.183)
 elif n==1:
  for j in range(3):
   p.crack(j*.079,219,2280,.119,.043)
   p.pulse(j*.079,54-5*j,.46,.067)
   p.metal(j*.079+.007,67-5*j,.193,.083)
 elif n in (2,20):
  p.sweep(.0,487.,2360.,.163,.136);p.metal(.059,69,.39,.272)
  p.crack(.053,1800.,7291.,.069,.16)
  p.chime(.116,12,74,.33,.19)
  p.pulse(.094,38,.391,.14)
  p.roll(.08,[76,81,88],.241,.037,.32)
  if n==20:
   p.sweep(.233,838.,1647.,.153,.284)
   p.chime(.39,8,81,.52,.126);p.roll(.52,[74,81],.192,.095,.264)
 elif n==3:
  p.sweep(.0,1610.,180.,.36,.197);p.sweep(.144,225.,2324.,.299,.216)
  p.roll(.316,[74,81],.286);p.crack(.07,730,7111,.048,.142,.043)
 elif n==4:
  for i in range(13):
   at=.024+.7*(i/13.)**1.42
   p.metal(at,84-(i*5)%12,.26,.039);p.crack(at,841,1767,.061,.029)
  p.sweep(.0,982.,116.,.148,.733);p.roll(.74,[57,62,69,74],.41,.022,.361)
 elif n==5:
  p.crack(.07,465,4210,.061,.242,.076)
  for j in range(3):p.sweep(j*.077,184+13*j,920+64*j,.197,.236)
  p.metal(.28,79,.18)
 elif n==6:
  p.pulse(.0,50,.46);p.roll(.014,[62,69,74,81],.47,.032,.27);p.sweep(.012,238.,580.,.136,.296)
 elif n==7:
  # A short intake and a double-edged impact, followed by falling cinders.
  p.sweep(.0,93.,690.,.206,.202)
  p.crack(.0,849,5220,.063,.153,.123)
  for j in (0,1):
   p.pulse(.17+j*.079,38-j*5,.713*pow(.79,j),.217)
   p.crack(.17+j*.079,122,1650,.171,.132)
  p.sweep(.24,1320.,220.,.158,.356)
  p.chime(.309,12,62,.59,.116)
 elif n==8:
  p.roll(.0,[62,69,72],.29,.043,.215);p.roll(.167,[69,76,79],.283,.039,.249)
 elif n==9:
  for i,j in enumerate([77,74,69,62]):p.drop(i*.059,j,.463,.78)
  p.pulse(.181,45,.48);p.crack(.179,648,2277,.122,.093)
 elif n==10:
  for j in range(4):
   p.pulse(j*.053,46+j*2,.37,.061);p.crack(j*.053,219,1784,.112,.041)
  p.roll(.183,[57,62],.372,.031,.139)
 elif n==11:
  p.sweep(.0,1900.,315.,.13,.147);p.crack(.023,1378,4807,.049,.222)
  p.roll(.109,[65,69,74,79],.343,.055)
 elif n==12:
  p.sweep(.0,911.,94.,.318,.184)
  p.roll(.012,[81,76,74,69],.207,.045,.108);p.pulse(.167,38,.58,.183);p.metal(.184,62,.32,.18)
 elif n==13:
  for j in range(3):p.metal(.075*j,81 if j%2 else 69,.318,.067)
  p.crack(.193,447,2661,.104,.072);p.pulse(.191,48,.51);p.metal(.191,60,.39)
 elif n==14:
  for i,note_id in enumerate([81,86,74]):
   p.sweep(.073*i,2200.,551.,.214,.083);p.metal(.073*i+.034,note_id,.311,.171)
  p.pulse(.18,50,.34)
 elif n==15:
  p.pulse(.07,43,.59,.15);p.crack(.064,1698,5946,.152,.097);p.chime(.079,19,73,.28,.248)
  p.sweep(.01,1937.,275.,.159,.2)
 elif n==16:
  p.roll(.0,[65,72,77],.253,.023,.28);p.roll(.167,[69,74,81],.358,.04,.219)
  p.crack(.0,1063,2881,.053,.174,.042)
 elif n==17:
  p.crack(.015,1300,6600,.117,.072)
  p.roll(.03,[76,69,62],.326,.026,.149)
  p.sweep(.153,321.,1391.,.221,.273);p.metal(.301,81,.264)
 elif n==18:
  p.crack(.0,411,2210,.092,.274,.067)
  p.sweep(.0,799.,111.,.241,.384);p.sweep(.017,709.,138.,.139,.512)
  p.metal(.01,67,.226,.32,.046)
 elif n==19:
  for j in range(2):
   p.sweep(.158*j,473.,1657.,.17,.134);p.metal(.158*j+.082,79+7*j,.32,.249)
 elif n==21:
  p.crack(.0,381,3990,.081,.217,.028);p.sweep(.0,124.,747.,.164,.316)
  p.roll(.068,[50,57,62,65,69,74,77,81,86],.363,.049,.43);p.chime(.312,9,74,.437,.128)
 elif n==22:
  p.pulse(.0,38,.46,.293);p.sweep(.0,906.,107.,.366,.94)
  for i in range(6):p.drop(.096*i,62-i*3,.212,.74,.117)
  p.crack(.0,160,1923,.093,.393,.151);p.roll(.53,[57,53,50],.246,.072,.363)
 p.write('power%02d'%n,.682 if n in (4,7,20,21,22) else .534)
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 for n in range(23):play(n)
 for i in range(4):
  p=Patch(100+i,.34)
  for j in range(1+i):
   m=62+[0,5,7,12][j]
   p.crack(j*.037,710,5941,.079,.032);p.drop(j*.037,m,.326,1.31,.039)
  p.write('arc%d'%i,.431,tail=.047)
 for i in range(6):
  p=Patch(130+i,.84)
  p.pulse(.02,45+2*i,.377);p.metal(.042,[62,67,69,74,76,81][i],.279)
  p.sweep(.0,167+i*39,622+66*i,.184,.189)
  p.roll(.106,[65,69,74,81,79,86][i:i+2],.244,.057,.179)
  p.write('switch%d'%i,.497)
 p=Patch(172,.51);p.drop(.0,62,.381,1.37);p.metal(.063,81,.26,.124);p.write('cache',.47)
 p=Patch(183,.87);p.sweep(.0,290,1198,.206,.146);p.metal(.133,86,.28,.254);p.write('arrive',.48)
 p=Patch(206,.73);p.metal(.0,60,.18,.06);p.metal(.204,57,.173,.111);p.write('forecast',.381)
