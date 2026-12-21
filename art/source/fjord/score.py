#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Icebound Fjord. All timbres, motifs and sound effects are synthesized below.
No sample libraries. All cues are native-rate. 12 bars in D Dorian, 80 BPM.
"""
from pathlib import Path
import math, wave
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.ndimage import gaussian_filter1d
P=Path(__file__).resolve().parents[3]/'app/fjord/audio'
P.mkdir(exist_ok=True)
sr=24000
rng=np.random.default_rng(21701)
tau=math.tau
def clock(seconds):return np.arange(int(round(sr*seconds)))/sr
def note(n):return 440.*2**((n-69.)/12.)
def wave_hz(f,t):return np.sin(f*t*tau)
def shape(t,a=.014,d=.39):return (1.-np.exp(-t/a))*np.exp(-t/d)
def plume(sec,low=66,high=1100):
    t=clock(sec)
    band=butter(3,[low,high],btype='bandpass',fs=sr,output='sos')
    a=sosfilt(band,rng.standard_normal(len(t)))
    return a/np.std(a)
def glass(n,sec=2.,decay=.43):
    t=clock(sec);f=note(n)
    phase=t*f*tau
    a=(np.sin(phase+.26*np.sin(phase*1.998)*np.exp(-t*14))
       +.38*np.sin(phase*2.0034)*np.exp(-t*1.3)
       +.13*np.sin(phase*3.975)*np.exp(-t*4)
       +.077*np.sin(phase*5.06)*np.exp(-t*3.8))
    return shape(t,.0035,decay)*a
def low(n,sec=3.8):
    f=note(n);t=clock(sec)
    a=np.sin(tau*f*t+.37*np.sin(tau*.45*t))
    a+=.49*wave_hz(f*.993,t)+.18*wave_hz(f*1.998,t)
    return shape(t,.41,.965)*a*np.sin(np.pi*t/sec)
def bell(n,sec=1.2):
    t=clock(sec);f=note(n)
    a=wave_hz(f,t)+.39*wave_hz(f*1.502,t)+.15*wave_hz(f*2.002,t)
    return a*shape(t,.022,.34)
def drum(sec=.45):
    t=clock(sec)
    return np.sin(tau*(64.*t-1.53*np.exp(-t*67)))*shape(t,.0026,.101)
def drop(f=420.,sec=.27,sweep=.55):
    t=clock(sec)
    m=np.sin(tau*f*t*(1.+sweep*(1.-np.exp(-t*41.))))
    return m*shape(t,.004,.044)+plume(sec,290,2400)*shape(t,.003,.046)*.12
def swell(sec,lo,hi,base=.4):
    t=clock(sec)
    return plume(sec,lo,hi)*np.sin(np.pi*t/sec)**(1.+base)
def seq(seconds,clips):
    out=np.zeros(len(clock(seconds)))
    for start,a,gain in clips:
        i=int(start*sr)
        if i>=len(out):continue
        out[i:i+len(a)]+=a[:len(out)-i]*gain
    return out
def fade(x,sec):
    length=min(int(sec*sr),len(x)//2)
    w=np.sin(np.linspace(0,math.pi*.5,length))**2
    x[:length]*=w
    x[-length:]*=w[::-1]
    return x
def write(name,x,peak=.42,loop=False):
    if not loop:x=fade(x,.006)
    x=x-np.mean(x,axis=0)
    x*=peak/np.maximum(1e-6,np.max(np.abs(x)))
    y=np.round(x*32767.).astype('<i2')
    with wave.open(str(P/(name+'.wav')),'wb') as f:
        f.setnchannels(1 if y.ndim==1 else y.shape[1]);f.setsampwidth(2);f.setframerate(sr)
        f.writeframes(y.tobytes())
def echo(x,span=.113,cycles=4):
    return seq(len(x)/sr+.45,[(j*span,x,.34**j) for j in range(cycles)])
def cue(name,secs,pieces,peak=.38):
    write(name,echo(seq(secs,pieces),.118),peak)
def chord(name,ns,delta=.086,peak=.34):
    cue(name,1.25+len(ns)*delta,[(i*delta,glass(n,1.25,.32),1.-.033*i) for i,n in enumerate(ns)],peak)

# Splash pair, short movement blips and separate UI timbres
write("tap",drop(609.,.16,.23),.19)
write("move",drop(325.,.25,.36),.17)
cue("split",.53,[(0,drop(315.),1),(.085,drop(449.),.91)],.32)
cue("join",.62,[(0,drop(513.),1),(.088,drop(372.),.87)],.33)
chord("start",[50,57,64,69],.113)
chord("collect",[78,81,86],.07,.28)
chord("rise",[62,69,76,81],.087)
chord("sink",[69,65,60,57],.091)
chord("ease",[69,74],.093,.26)
cue("lock",1.7,[(0,drum(),1.2),(0,glass(57),.76),(.05,glass(74),.77),(.193,glass(81),.52),(.18,swell(.67,950,3800),.056)])
cue("warn",1.45,[(k*.52,glass(64,.34,.11),1.) for k in range(3)]+[(i*.52,drum(.2),.88) for i in range(3)],.35)
cue("dash",1.25,[(0,swell(.93,130,1700),.23),(.28,swell(.78,1200,4800),.095)]+[(i*.063,drop(270+i*38),.5) for i in range(8)],.38)
cue("spin",1.18,[(0,swell(1.,120,830),.28)]+[(i*.093,drop(537-i*38,sweep=-.46),.6) for i in range(7)],.36)
cue("freeze",1.62,[(0,swell(1.01,350,2600),.12)]+[(.12*i+.03,glass(n,.92,.21),.43) for i,n in enumerate([81,76,69,74,86])])
def snap(sec,lo,hi,decay):
    return plume(sec,lo,hi)*shape(clock(sec),.00058,decay)
fracture=[(0,snap(1.61,43,235,.39),.68),(0,drum(),1.5),
          (.1,swell(1.45,360,1420),.087),(.28,snap(.72,79,650,.105),.27)]
for i in range(32):
    t=(i/32.)**1.5*.93
    fracture+=[(t,snap(.2,480,6900,.014+.029*rng.random()),.44*np.exp(-t*2.8)),
               (t,glass(60+int(31*rng.random()),.68,.094),.29*np.exp(-t*1.37))]
cue("break",1.94,fracture,.53)
cue("foam",.53,[(0,snap(.5,158,953,.112),.185),(.083,snap(.37,610,3900,.069),.091)]+[(i*.024,drop(251+int(rng.random()*227),.16),.18) for i in range(7)],.22)
cue("win",3.04,[(.0,low(38,2.5),1),(.0,drum(),.46),(.39,low(45,2.19),1.3),(1.,low(50,1.84),.95)]+[(a,bell(v,1.65),.74) for a,v in zip([0,.102,.25,.498,.81,.817,.82,1.14,1.174],[57,62,69,76,69,74,81,86,78])],.39)
cue("lose",2.63,[(0,low(38,2.43),1.6)]+[(a,glass(v,1.6,.47),.55) for a,v in zip([0,.21,.42,.69,.714],[69,65,60,50,57])],.32)

# Looping soundscape. Overspill from long tails is folded to both sides of the seam.
seconds=36.
dur=int(seconds*sr)
score=np.zeros((dur,2))
def add(start,data,vol,pan):
    data=fade(data,.022)
    a=np.stack([data*vol*math.sqrt(.5-.5*pan),data*vol*math.sqrt(.5+.5*pan)],axis=1)
    i=int(start*sr)%dur
    count=min(len(a),dur-i)
    score[i:i+count,:]+=a[:count,:]
    if count<len(a):score[:len(a)-count,:]+=a[count:,:]
beat=.75
for k in range(21):
    add(k*1.729,swell(4.8,83,460),.031,rng.random()-.5)
    add(k*1.729+.3,swell(3.,1060,2570),.006,rng.random()*1.5-.75)
bars=[(38,45,53),(36,43,52),(43,50,59),(38,45,53),(41,48,57),(36,43,52),(43,50,59),(33,40,55),(38,45,53),(36,43,52),(31,43,50),(33,45,52)]
phrase=[[74,81,76],[72,67],[71,74,79,83],[81,76],[77,81,84],[79,76,72],[71,74,79],[76,72],[69,74,81,76],[84,79],[71,74,79],[76,69]]
for i,root in enumerate(bars):
    t=i*3.
    for j,n in enumerate(root):
        add(t+j*.035,low(n,4.35),[.69,.31,.267][j],[.0,-.22,.32][j])
    for j,n in enumerate(phrase[i]):
        at=t+beat*[.0,1.5,2.5,3.5][j]+.02*rng.random()
        pan=rng.random()*.83-.42
        k=.121+.021*rng.random()
        add(at,glass(n,2.,.372),k,pan)
        add(at+beat*.75,glass(n-12,2.,.34),k*.37,-pan)
    for j in [0,2.5]:
        add(t+j*beat,drum(),.18,.02)
for j in range(3):
    score+=np.roll(score[:,::-1],int(sr*[.283,.504,.795][j]),axis=0)*[.18,.13,.1][j]
write("fjord",score,.285,loop=True)
print(len(list(P.glob('*.wav'))),'original PCM cues,',sr,'Hz')
