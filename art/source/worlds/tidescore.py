#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Original looped scores and one-shot cues for Atlas, no external samples.
The orchestral layer and rhythm layer share a beat grid down to the frame.
Usage: FFMPEG=/path/to/ffmpeg python3 art/source/worlds/tidescore.py
"""
from pathlib import Path
from functools import lru_cache
import os,sys,math,json,subprocess as sp,wave
import numpy as np
from scipy.signal import butter,sosfilt
from catalogue import ALL,GAME,REPORT
audio=GAME.parent/'audio'/'atlas'
audio.mkdir(parents=True,exist_ok=True)
encoder=os.environ.get('FFMPEG',os.environ.get('FF','ffmpeg'))
rate=32000
tau=2*math.pi
# Four-bar bass motion, a second eight-bar contrast and the cadence share a
# modal collection. Each written motif is a sequence of (beat, degree, length).
pieces={
    'suntrail':(90,45,[0,2,4,7,9],[0,3,4,2, 0,1,3,2, 4,3,2,1, 0,4,3,0], 'reed',
      [(0,4,.5),(.75,5,1.1),(2.25,7,.75),(3.5,6,.45),(4,4,1.8),(6.5,3,.5),(7.25,4,.5)]),
    'rainwood':(96,48,[0,2,5,7,9,10],[0,5,2,3, 0,1,2,5, 2,1,3,5, 0,2,1,0], 'wood',
      [(.5,3,.6),(1.5,6,.35),(2,7,.72),(3,6,.42),(4.25,9,.54),(5,7,1.6),(7,4,.34)]),
    'kiln':(108,43,[0,1,3,5,7,8,10],[0,1,0,6, 0,2,3,1, 5,2,3,6, 3,1,6,0], 'wire',
      [(0,7,.56),(.75,4,.53),(2,7,1.1),(3.5,8,.28),(4,7,.66),(4.75,4,.51),(6,6,1.1)]),
    'bluewater':(84,46,[0,2,4,5,7,9,10],[0,4,5,3, 0,6,3,4, 5,2,3,1, 5,3,4,0], 'reed',
      [(0,6,.75),(1,7,1.37),(2.5,9,.66),(3.5,8,1.73),(5.5,5,1.24),(7,4,.67)]),
    'quartz':(93,49,[0,2,3,7,9],[0,2,1,3, 4,2,1,0, 2,3,4,1, 3,1,2,0], 'bowl',
      [(.5,3,.7),(1,6,.65),(2.25,7,.45),(3.5,8,.71),(4.25,6,.82),(5.5,5,1.3),(7,3,.42)]),
    'glacier':(77,50,[0,2,3,5,7,8,10],[0,6,3,4, 5,6,2,4, 3,5,2,1, 5,3,6,0], 'bowl',
      [(0,7,1.5),(2.25,6,.72),(3,4,1.4),(5.5,3,.51),(6,5,1.07),(7.5,4,.34)]),
    'bastion':(102,43,[0,2,3,5,7,9,10],[0,3,0,6, 0,5,3,4, 2,1,3,6, 4,5,6,0], 'wire',
      [(.25,4,.5),(1,7,1.6),(3,9,.67),(4,11,1.12),(5.5,9,.47),(6,7,.42),(7,4,.5)]),
    'orbit':(88,47,[0,2,4,6,7,9,11],[0,2,1,4, 3,4,5,2, 5,1,6,4, 2,3,1,0], 'orbit',
      [(0,4,1.3),(1.75,8,.51),(2.5,7,.71),(3.75,10,1.21),(5.5,11,.6),(6.5,8,1.)]),
}
sets={
    'suntrail':[1,6,18,27,31,39,42,45,51,52],
    'rainwood':[4,7,10,17,20,21,22,30,38,56],
    'kiln':[3,24,26,41,44,53],
    'bluewater':[11,14,19,28,32,34,36,37,40,55],
    'quartz':[5,12,15,29,33,47,48,58],
    'glacier':[9,23,35,43,46,50,54],
    'bastion':[8,16,25,49,59],
    'orbit':[13,57]
}
def tspan(duration):
    return np.arange(round(duration*rate),dtype=np.float64)/rate
def key(n):
    return 440*2**((n-69)/12)
def fx_noise(t,lo,hi,seed):
    data=np.random.default_rng(seed).normal(0,1,len(t))
    data=sosfilt(butter(2,(lo,hi),btype='bandpass',fs=rate,output='sos'),data)
    return data/max(.0001,np.std(data))
def note(tone,n,duration,seed=0):
    f=key(n)
    t=tspan(duration)
    a=t*tau*f
    if tone=='pad':
        phase=a+.06*np.sin(t*4.7+seed*.12)
        sample=.51*np.sin(phase)+.26*np.sin(a*1.004)+.23*np.sin(a*.996)+.105*np.sin(2*a+.2)+.05*np.sin(3*a)
        env=np.sin(np.pi*t/duration)**1.55
    elif tone=='bass':
        sample=np.sin(a+.17*np.exp(-t/.055)*np.sin(a))+.32*np.sin(2*a)+.18*np.sin(3*a)
        env=(1-np.exp(-t/.026))*np.exp(-t/(duration*.72))
    elif tone=='wood':
        sample=np.sin(a)+.38*np.sin(a*2.997)*np.exp(-t/.095)+.18*np.sin(a*5.019)*np.exp(-t/.052)
        sample+=.061*fx_noise(t,470,3700,seed)*np.exp(-t/.037)
        env=(1-np.exp(-t/.002))*np.exp(-t/(duration*.29))
    elif tone=='bowl':
        sample=np.sin(a)+.27*np.sin(2.006*a+.7)+.19*np.sin(3.941*a)*np.exp(-t/.39)+.12*np.sin(4.997*a)*np.exp(-t/.068)
        env=(1-np.exp(-t/.004))*np.exp(-t/(duration*.33))
    elif tone=='wire':
        sample=sum(np.sin(a*i*(1+i*i*.000091)+.16*i)*np.exp(-t*(i-1)*3.)/i for i in range(1,9))
        env=(1-np.exp(-t/.003))*np.exp(-t/(duration*.39))
    elif tone=='reed':
        phase=a+.18*np.sin(5.4*tau*t)*(1-np.exp(-t/.2))-.34*np.exp(-t/.045)
        sample=np.sin(phase)+.21*np.sin(phase*2)+.12*np.sin(phase*3)+.048*fx_noise(t,1200,5100,seed)
        env=(1-np.exp(-t/.081))*np.sin(np.pi*t/duration)**.75
    else:
        sample=np.sin(a+1.02*np.sin(a*1.998)*np.exp(-t/.31))+.18*np.sin(a*.5)
        env=(1-np.exp(-t/.017))*np.exp(-t/(duration*.36))
    return sample*env*np.clip((duration-t)/.045,0,1)**1.3
def drum(name,seed):
    t=tspan(.64)
    if name=='deep':
        return (.84*np.sin(tau*(59*t+4*(1-np.exp(-t/.041))))+.19*fx_noise(t,110,900,seed)*np.exp(-t/.035))*np.exp(-t/.126)*np.minimum(t/.003,1)
    if name=='edge':
        return (.61*np.sin(tau*162*t)+.42*fx_noise(t,390,2800,seed))*np.exp(-t/.084)*np.minimum(t/.002,1)
    if name=='shell':
        return fx_noise(t,2800,8100,seed)*np.exp(-t/.031)*np.minimum(t/.009,1)
    return (.68*np.sin(tau*263*t)+.26*np.sin(tau*421*t)+.43*fx_noise(t,1200,4700,seed))*np.exp(-t/.043)*np.minimum(t/.002,1)
def layer(mix,at,x,amp,pan):
    marker=int(round(at*rate))%len(mix)
    stereo=np.column_stack([x*((1.-pan)*.5)**.5,x*((1.+pan)*.5)**.5])
    lead=min(len(x),len(mix)-marker)
    mix[marker:marker+lead]+=amp*stereo[:lead]
    if lead<len(x):mix[:len(x)-lead]+=amp*stereo[lead:]
def spatial(x,beat,amount):
    out=x.copy()
    for d,a in [(.375,.24),(.75,.17),(1.507,.11),(2.04,.058),(3.125,.026)]:
        out+=np.roll(x[:,::-1],int(d*beat*rate),axis=0)*(a*amount)
    return out
def balance(x,unit,limit):
    x=x-np.mean(x,axis=0)
    rms=np.sqrt(np.mean(x*x))
    x*=unit/rms
    return limit*np.tanh(x/limit)
def save(name,x):
    file=audio/(name+'.ogg')
    sp.run([encoder,'-hide_banner','-loglevel','error','-y','-f','f32le','-ar',str(rate),'-ac','2','-i','-','-map_metadata','-1','-c:a','libvorbis','-q:a','3.8',str(file)],input=x.astype('<f4').tobytes(),check=True)
    read=sp.check_output([encoder,'-hide_banner','-loglevel','error','-i',str(file),'-f','f32le','-'])
    z=np.frombuffer(read,dtype='<f4').reshape(-1,2)
    peak=np.abs(z).max()
    assert len(z)==len(x) and peak<.99 and np.isfinite(z).all(),(name,len(z),len(x),peak)
    return {'file':file.name,'frames':len(z),'rate':rate,'peak_db':round(20*math.log10(float(peak)),1),
        'rms_db':round(10*math.log10(float((z*z).mean())),1),'seam':round(float(abs(z[-1]-z[0]).max()),5)}
def make(name):
    bpm,tonic,scale,basses,lead,melody=pieces[name]
    variant=list(pieces).index(name)
    beat=60/bpm
    duration=64*beat
    rng=np.random.default_rng(203110+variant)
    def pitch(k):return tonic+12*(k//len(scale))+scale[k%len(scale)]
    music=np.zeros((round(duration*rate),2))
    action=np.zeros_like(music)
    def put(k,tone,at,length,gain,pan=0.,lift=0,bus=music):
        layer(bus,beat*at,note(tone,pitch(k)+lift,length*beat,int(rng.integers(1000000))),gain,pan)
    for bar,k in enumerate(basses):
        z=bar*4
        lift=(bar//4)%2
        # Long tails fold over the loop seam, including delays.
        put(k,'bass',z,3.86,.296,0.,-12)
        for h,pos in zip([0,2,4],[-.44,.32,.56]):
            put(k+h,'pad',z-.87+h*.045,5.78,.131 if h else .16,pos,-12 if h==4 else 0)
        rot=(bar+variant)%3
        for j in [0,1.5,2.5,3.5]:
            if not lift and j==3.5:continue
            step=[0,2,4,2,5][(int(j)+rot)%5]
            put(k+step,'wood' if variant%3 else 'wire',z+j,.94,.128+.013*rot,.42*math.sin(bar+j*3))
        if not bar%2:
            phrase=bar//2
            for index,(at,h,d) in enumerate(melody):
                if phrase in [0,3,7] and index in [2,3,5]:continue
                step=h+(1 if phrase in [2,5] and index<4 else 0)
                if phrase in [3,6]:step=2*k+len(scale)-step+(2 if k<2 else -1)
                peak=.175 if lead=='reed' else .229
                put(step,lead,z+at,d+(.16 if lead=='reed' else .55),peak*(1.+rng.uniform(-.07,.07)),.13*math.sin(.6*bar))
        hit=[0,2.5] if bar%4!=3 else [0,1.5,2.25,3.5]
        if variant in [2,6]:hit=[0,1.5,2,3.25]
        if variant in [3,5,7] and not lift:hit=[0,2.75]
        for j in hit:
            layer(action,(z+j)*beat,drum('deep',bar+variant),.78 if j==0 else .53,0.)
        for j in [1,3]:
            layer(action,(z+j)*beat,drum('edge' if (bar+int(j))%3 else 'stick',bar+7),.28,-.15)
        for j in [0.5,1.5,2.5,3.5,3.75]:
            if j==3.75 and bar%4 not in [1,3]:continue
            layer(action,(z+j)*beat,drum('shell',bar+int(j*80)),.059+.012*lift,.37*math.cos(j*4))
        for j in [.75,2.,3.25]:
            put(k+(4 if j==2 else 0),'wood',z+j,1.24,.164,.18,-12,bus=action)
    return [save(name,balance(spatial(music,beat,.89),.133,.78)),save(name+'-wake',balance(spatial(action,beat,.39),.106,.76))]
def cues():
    # Each timbre is keyed to a physical action, with harmonics between
    # 140 Hz and 6 kHz so small speakers still carry the cue.
    parts={'gust':(290,155,820,3000,.71),'flame':(165,83,70,1550,.95),
        'sluice':(150,530,320,2070,.83),'hoist':(104,184,85,768,.76),
        'prism':(271,681,1900,5300,.86),'lift':(182,631,390,2900,.7),
        'shore':(197,89,102,680,.6),'discovery':(472,725,2600,4500,.52),
        'brace':(234,136,80,460,.41),'beacon':(345,510,1900,3400,.58)}
    for i,(name,(f0,f1,lo,hi,dur)) in enumerate(parts.items()):
        t=tspan(dur)
        glide=tau*(f0*t+.5*(f1-f0)*t*t/dur)
        feather=np.sin(np.pi*t/dur)**1.54
        attack=(1-np.exp(-t/.0027))*np.exp(-5.1*t/dur)
        noise=fx_noise(t,lo,hi,55+i)
        air=.17 if name in ['gust','sluice','flame','shore'] else .061
        x=(.49*np.sin(glide)+.19*np.sin(glide*2.01))*attack+air*noise*feather
        if name in ['hoist','brace']:x+=np.sin(tau*394*t)*np.maximum(np.cos(tau*7.*t),0)**8*attack
        if name in ['prism','discovery','beacon']:x+=np.sin(glide*1.51)*.18*feather
        mix=np.zeros((round((dur+.45)*rate),2))
        layer(mix,0,x,.7,-.19)
        layer(mix,.083,x,.27,.29)
        layer(mix,.22,x,.12,.52)
        write(name,mix)
    chime=np.zeros((rate*2,2))
    for i,n in enumerate([62,69,74,78,81,86]):
        layer(chime,i*.095,note('bowl',n,1.49),.26-i*.017,(i-2.5)*.16)
    write('honour',chime)
def write(name,x):
    y=np.round(32767.*balance(x,.038,.46)).astype('<i2')
    with wave.open(str(audio/(name+'.wav')),'wb') as w:
        w.setnchannels(2);w.setframerate(rate);w.setsampwidth(2);w.writeframes(y.tobytes())
def main():
    if sorted(sum(sets.values(),[]))!=[i for i in ALL if i!=2]:raise RuntimeError('unscored field')
    if len(sys.argv)>1:
        for name in sys.argv[1:]:print(name,make(name),flush=True)
        return
    cues()
    ledger={}
    for key in pieces:
        ledger[key]={'bpm':pieces[key][0],'maps':sets[key],'layers':make(key)}
        print(key,ledger[key]['layers'],flush=True)
    (REPORT/'soundtrack.json').write_text(json.dumps(ledger,indent=2)+'\n')
    names=['']*60
    for key,ids in sets.items():
        for n in ids:names[n]=key
    (GAME/'soundtrack.gd').write_text('# Generated by art/source/worlds/tidescore.py\nextends RefCounted\nconst THEME := '+json.dumps(names)+'\n')
if __name__=='__main__':main()
