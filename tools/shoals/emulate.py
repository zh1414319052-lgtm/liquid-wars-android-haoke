# SPDX-License-Identifier: GPL-3.0-or-later
"""Visible-input smoke runs on the local MuMu instance, 2400x1080 landscape.
No instrumentation, no edits to the device's saves. Check current app before
every operation. Keep native screenshots, timings, selected cards and PIDs.
The activity must already be open, on the 3D page."""
from pathlib import Path
import argparse,subprocess,os,time,io,sys,json
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'art/source/shoals'))
import roster as ro
parser=argparse.ArgumentParser()
parser.add_argument('--package',required=True)
parser.add_argument('--dest',type=Path,required=True)
parser.add_argument('--current',type=int,required=True)
parser.add_argument('--phase',choices=['home','paused','results','map'],default='home')
parser.add_argument('--photos',action='store_true')
parser.add_argument('--long',action='store_true')
parser.add_argument('--split',action='store_true')
parser.add_argument('--measure',action='store_true')
parser.add_argument('--speed',type=float,default=1.)
parser.add_argument('charts',nargs='+')
A=parser.parse_args()
app=A.package
assert app in ('com.xenris.liquidwarsos.haoke','com.xenris.liquidwarsos.haoke.atlas','com.xenris.liquidwarsos.haoke.atlas.lite')
serial=os.environ['ANDROID_SERIAL']
assert serial.startswith('127.0.0.1:') and os.environ.get('ANDROID_ADB_SERVER_PORT')=='5139',serial
A.dest.mkdir(exist_ok=True,parents=True)
pid0=None
manifest=open(A.dest/'events.jsonl','a',encoding='utf8')
def cli(*args):
 return subprocess.run(['adb','-s',serial,*map(str,args)],capture_output=True,check=True,timeout=20).stdout
def shell(text):return cli('shell',text).decode('utf-8','replace').strip()
def event(*fields):print(json.dumps([time.time(),*fields],ensure_ascii=False),file=manifest,flush=True)
def guard():
 q=shell("dumpsys window | grep -m1 mCurrentFocus;pidof "+app+":fjord")
 if app+'/' not in q or 'FjordActivity' not in q or not q.splitlines()[-1].isdigit():raise RuntimeError('Expected live game (no action taken): '+q)
 pid=q.splitlines()[-1]
 if pid0 and pid0!=pid:raise RuntimeError('Process replaced')
 return pid
def rest(t):time.sleep(t*A.speed)
def tap(x,y,t=.36):
 guard();event('tap',x,y)
 cli('shell','input','tap',x,y);rest(t)
def hold(x,y,t=.36):
 # Keep one finger stationary: the intentional-use path also works
 # when a moving formation covers a compact battle control.
 guard();event('hold',x,y,264)
 cli('shell','input','swipe',x,y,x,y,264);rest(t)
def back():
 guard();event('back')
 cli('shell','input','keyevent',4);rest(.78)
def swipe(x,y,a,b,ms=355):
 guard();event('drag',x,y,a,b,ms)
 cli('shell','input','swipe',x,y,a,b,ms);rest(.16)
def rgba(label):
 guard()
 p=base/(label+'.png')
 shot=cli('exec-out','screencap','-p')
 p.write_bytes(shot)
 im=Image.open(io.BytesIO(shot))
 if im.size!=(2400,1080):raise ValueError(im.size)
 event('photo',p.relative_to(A.dest).as_posix(),len(shot))
 return np.array(im.convert('RGB').resize((600,270),Image.Resampling.BOX))
def isblue(v,box):
 x,y,a,b=[round(e/4)for e in box]
 f=v[y:b,x:a].astype('f')
 return np.mean((f[:,:,0]<156)&(f[:,:,1]>160)&(f[:,:,2]>182))
def near(v,a,b,c,d):return v[b:d,a:c].astype(float)
def error(im,ref):return np.mean(np.abs(im.astype(float)-ref.astype(float)))
def light(v,x,y,a,b):
 q=near(v,x,y,a,b)
 return np.mean(np.min(q,axis=2)>160.)
def check(ok,message):
 if not ok:raise AssertionError(message)
def home(v):
 return isblue(v,[182,679,348,737])>.66 and light(v,33,39,170,69)>.061
def play(v):
 # Test both white bars. The cancel caption in placement mode also
 # contains bright pixels nearby, with no left-hand pause bar.
 return light(v,13,11,14,18)>.71 and light(v,16,11,18,18)>.71
def pause(v):
 return isblue(v,[1713,222,2064,299])>.51
def final(v):return isblue(v,[1576,868,2015,945])>.44
def err(log='android'):
 lines=cli('logcat','-d','--pid='+pid0)
 (A.dest/(log+'.log')).write_bytes(lines)
 fatal=[s[:243] for s in lines.decode('utf-8','replace').split('\n') if any(w in s for w in ('SCRIPT ERROR:','ERROR:','SHADER ERROR:','FATAL EXCEPTION','Fatal signal','Invalid get index','Parse Error'))]
 if fatal:raise RuntimeError(fatal[:4])
def measure(label):
 if not A.measure:return
 guard()
 lines=shell('layer=$(dumpsys SurfaceFlinger --list | grep "^SurfaceView.*FjordActivity.*BLAST" | head -1); test -n "$layer" && dumpsys SurfaceFlinger --latency "$layer"').splitlines()
 if len(lines)<2:
  event('sampling-unavailable',label);return
 data=[list(map(int,q.split()))for q in lines[1:] if len(q.split())==3 and q.split()[1].isdigit()]
 ts=np.array(sorted({q[1]for q in data if 0<q[1]<2**63-1}),dtype=np.int64)
 if len(ts)<3:
  event('sampling-unavailable',label);return
 dur=np.diff(ts)*1.e-6
 fps=round(float(1000/np.mean(dur)),2)
 stats=dict(label=label,refresh_ns=int(lines[0]),presentations_ns=ts.tolist(),samples=len(ts),fps=fps,p95_ms=round(float(np.percentile(dur,95)),3),worst_ms=round(float(max(dur)),3))
 if label=='lane':
  txt=shell('dumpsys meminfo '+pid0)
  (base/'memory.txt').write_text(txt)
  row=next((s for s in txt.splitlines() if 'TOTAL PSS:' in s),'')
  if row:stats['pss_kib']=int(row.split('TOTAL PSS:')[1].split()[0])
 (base/(label+'-frames.json')).write_text(json.dumps(stats,indent=1))
 event('presented',label,len(ts),fps,stats.get('pss_kib'))
def until(label,condition,n=5):
 for step in range(n):
  img=rgba(label)
  if condition(img):return img
  event('transit',label,step+1)
  rest(.41)
 raise RuntimeError('Timed out on '+label)
def select(r,current,phase):
 if phase=='paused':tap(1886,795,.86)
 elif phase=='results':tap(536,914,.93)
 if phase!='map':
  menu=until('lobby',home)
  tap(614,446,.57)
 old=(current-1)//10
 new=(r['num']-1)//10
 while old!=new:
  if (new-old)%5<3:tap(1458,976,.34);old=(old+1)%5
  else:tap(942,976,.34);old=(old-1)%5
 f=rgba('atlas')
 j=(r['num']-1)%10
 x=121+(j%5)*436
 y=185+(j//5)*336
 # Compare the rendered card to the chart-specific miniature. Require the
 # actual page and artwork and stop if the menu or the page is unexpected.
 crop=near(f,round((x+11)/4),round((y+9)/4),round((x+400)/4),round((y+180)/4))
 actual=np.array(Image.open(ro.GFX/'cards'/(r['tag']+'.webp')).convert('RGB').resize((crop.shape[1],crop.shape[0])))
 mae=error(crop,actual)
 event('card',r['tag'],float(mae))
 check(mae<13,'Wrong page or card '+str(mae))
 tap(x+205,y+122,.86)
 until('selected',home,15)
def photos(r):
 tap(1780,542,.58)
 for label,delay in [('full',0),('detail',.56),('duel',.96),('melee',1.42),('charge',.74),('crowd',1.43),('frost',1.03)]:
  if delay:tap(1711,502,delay)
  v=rgba(label)
  f=Image.open(ro.OUTPUT/r['tag']/('reference-'+label+'.png')).convert('RGB').resize((600,270),Image.Resampling.BOX)
  ref=np.asarray(f)
  limit=12. if label in ['full','detail'] else 23.
  def matches(q):
   if error(q,ref)>=limit:return False
   return label=='full' or error(q,prior)>5.6
  if not matches(v):v=until(label,matches,12)
  diff=float(error(v,ref));event('projection',label,diff)
  prior=v
  check(diff<limit,'Photo mode drift at '+label+' '+str(diff))
 back()
 if A.photos:return
def run(r):
 n=r['sides']
 tap(327+123*(n-2),571,.19)
 tap(527,709,.62)
 start=until('start',play)
 # Send the player's own fleet past the opening gate, then issue a pursuit.
 swipe(1171,491,1511,481,330)
 if A.split:
  hold(366,1005,.19)
  v=rgba('squads')
  check(play(v),'Missing squad controls')
 hold(2339,59,.77)
 v=rgba('gfull');check(play(v),'Missing play field')
 tap(1200,542,.33)
 if A.long:
  tx,ty=r['points'][3]
  tap(round(1200+(tx-600)*1080/764),round(540+(ty-360)*1080/764),.29)
  rest(.44)
  rgba('junction')
  measure('junction')
 hold(2339,59,.53)
 hold(1200+round((1-(n-1)*.5)*174),59,.44)
 closeup=rgba('path')
 check(play(closeup),'No follow view')
 rest(.78);rgba('edge')
 if A.long:
  for label,delay in [('clash',1.61),('current',1.16),('lane',1.89),('mechanism',.85),('hazard',1.87)]:
   if label=='mechanism':
    # An early elimination can put the spectator in overview already.
    # Compare only the always-present full-screen glyph with those seen
    # in the same battle. A second tap would return to close-up.
    def glyph(a):return near(a,580,10,590,20)
    if error(glyph(frame),glyph(start)) < error(glyph(frame),glyph(v)):
     hold(2339,59,.72)
   rest(delay)
   frame=rgba(label)
   if label in ['clash','lane','hazard'] and play(frame):measure(label)
   if final(frame) and not play(frame):
    (base/(label+'.png')).replace(base/'results.png')
    return 'results' 
 hold(61,58,.36)
 v=until('pause',lambda v:pause(v) or final(v),3)
 if pause(v):return 'paused'
 if final(v):
  (base/'pause.png').replace(base/'results.png')
  return 'results'
 raise AssertionError('No pause or finish')
if __name__=='__main__':
 pid0=guard()
 current=A.current;phase=A.phase
 event('start',app,serial,pid0,sys.argv)
 selection=list(ro.selected(A.charts))
 try:
  for r in selection:
   base=A.dest/r['tag'];base.mkdir(exist_ok=True)
   event('map',r['num']);start=time.monotonic()
   select(r,current,phase)
   photos(r)
   phase='home' if A.photos else run(r)
   current=r['num']
   err()
   event('done',current,phase)
   print(current,r['name'],r['sides'],phase,round(time.monotonic()-start,1),'s',flush=True)
 finally:
  manifest.close()
  err()
