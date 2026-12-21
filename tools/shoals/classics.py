# SPDX-License-Identifier: GPL-3.0-or-later
"""Both original maps through the independent Android launcher, MuMu 1."""
import os,sys,xml.etree.ElementTree as et,re,subprocess as sp,time,threading
from pathlib import Path
qa=Path(os.environ['QA'])
pkg=os.environ['TEST_PACKAGE']
assert pkg in ('com.xenris.liquidwarsos.haoke','com.xenris.liquidwarsos.haoke.atlas.lite')
assert os.environ['ANDROID_SERIAL']=='127.0.0.1:16416' and os.environ['ANDROID_ADB_SERVER_PORT']=='5139'
def adb(*args):
 return sp.run(['adb','-s',os.environ['ANDROID_SERIAL'],*map(str,args)],capture_output=True,check=True,timeout=20).stdout.decode('utf8','replace')
def snap(n):
 sp.run(['adb','-s',os.environ['ANDROID_SERIAL'],'exec-out','screencap','-p'],stdout=(qa/(n+'.png')).open('wb'),timeout=20,check=True)
prefixes=dict(s="SinglePlayerGameSetupActivity",g="GameActivity",b="ClassicSandboxActivity",m="MainMenuActivity",a="FjordActivity")
def focus():
 return adb('shell','dumpsys window | grep -m 1 mCurrentFocus').strip()
def guard(where):
 active=focus()
 if not any(pkg+'/com.xenris.liquidwarsos.activities.'+prefixes[x]+'}' in active for x in where):
  raise RuntimeError('Not in requested activity '+where+': '+active)
def pt(*cs):
 start=time.monotonic();shots=[]
 for command in cs:
  t,where,*v=command
  time.sleep(max(0,t-(time.monotonic()-start)))
  guard(where)
  print(round(time.monotonic()-start,3),where,v,flush=True)
  if type(v[0])==str:
   if v[0].startswith('@'):adb('shell','input','keyevent',v[0][1:])
   else:
    th=threading.Thread(target=snap,args=(v[0],))
    th.start();shots.append(th)
  elif len(v)==2:adb('shell','input','tap',*v)
  else:adb('shell','input','swipe',*v)
 for th in shots:th.join()
 for t,where,key,*rest in cs:
  if isinstance(key,str) and not key.startswith("@") and (qa/(key+".png")).stat().st_size<4000:raise RuntimeError(key)
def events(n=7):
 print('\n'.join(adb("logcat","-d","-s","Classic2D:I").splitlines()[-n:]))
tag=os.environ['TEST_TAG']
(qa/tag).mkdir(exist_ok=True)
def photo(k):return tag+'/'+k
def leave():
 pt((0,'g','@4'))
 time.sleep(.36)
 guard('g')
 snap(photo('leave'+str(time.monotonic_ns())))
 guard('g')
 # An adb pipe has no controlling tty on this image. Create and remove an
 # isolated temporary hierarchy in one shell, only while our dialog is up.
 dump=adb("shell",'f=$(mktemp /data/local/tmp/fjord-dialog.XXXXXX) || exit 2; trap \'rm -f "$f"\' EXIT; if uiautomator dump "$f" >/dev/null; then cat "$f"; fi')
 if '<hierarchy' not in dump:raise RuntimeError("No dialog hierarchy")
 node=et.fromstring(dump[dump.index('<?xml'):dump.index('</hierarchy>')+12])
 button=next(k for k in node.iter('node')if k.get('resource-id')=='android:id/button1' and k.get('package')==pkg and k.get('text')in ('离开','Leave'))
 x,y,u,v=map(int,re.findall(r'\d+',button.attrib['bounds']))
 pt((0,'g',(x+u)//2,(y+v)//2),(.92,'s',photo('returned')))
def one(i):
 n=str(i)
 pt((0,'s',1480 if i==48 else 2030,190),
    (.48,'s',1454,854),
    (.94,'s',photo(n+'setup')),
    (1.48,'s',1561,998),
    (2.55,'g',photo(n+'intro')),
    (5.76,'g',1103,431,1584,586,377),
    (7.02,'g',photo(n+'live')),
    (7.69,'g',241,1040),
    (8.11,'g',694,508,1271,669,331),
    (9.05,'g',photo(n+'split')),
    (9.63,'g',1923,35),
    (10.23,'g',photo(n+'pause')),
    (10.96,'g',1923,35),
    (11.85,'g',photo(n+'resume')))
 events(3)
 logs=adb('logcat','-d','-s','Classic2D:I').strip().splitlines()
 assert f'match map={i} ' in logs[-1] and f'flip={3 if i==48 else 2}' in logs[-1]
 leave()
def pair():
 pt((0,'a',678,964),(1.36,'s',photo('classics')))
 one(48)
 one(40)
 pt((0,'s','@4'),(1.67,'a',photo('back3d')),(2.61,'a',695,975),(3.77,'s',photo('saved')),(4.34,'s','@4'),(6.56,'a',photo('again')))
 print('Both maps returned to 3D')

import numpy as np
from PIL import Image
from scipy import ndimage as nd
def extract(where):
 guard(where)
 text=adb('shell','f=$(mktemp /data/local/tmp/atlas-item.XXXXXX) || exit 2; trap \'rm -f "$f"\' EXIT; if uiautomator dump "$f" >/dev/null; then cat "$f"; fi')
 if '<hierarchy' not in text:raise RuntimeError('Cannot inspect item dialog')
 tree=et.fromstring(text[text.index('<?xml'):text.index('</hierarchy>')+12])
 return [(n.attrib['text'],[int(j)for j in re.findall(r'\d+',n.attrib['bounds'])]) for n in tree.iter('node') if n.get('package')==pkg and n.get('text')]
def point(label,where='b'):
 guard(where)
 snap(photo(label))
 return np.array(Image.open(qa/(photo(label)+'.png')).convert("RGB"))
def where_item(im):
 # Look for the violet circular edge of the real pickup.
 f=(im[:,:,0]>=191)&(im[:,:,0]<=205)&(im[:,:,1]>=133)&(im[:,:,1]<=147)&(im[:,:,2]>247)
 f[:56]=0;f[988:]=0
 cut=nd.binary_closing(f,structure=np.ones((3,3),bool))
 labels,_=nd.label(cut)
 suspects=[]
 for rows,cols in nd.find_objects(labels):
  x,y=cols.start,rows.start
  w,h=cols.stop-x,rows.stop-y
  area=cut[rows,cols].sum()
  if 41<w<83 and 41<h<83 and area>156 and abs(w-h)<10:suspects.append([int(area),int(x+w*.5),int(y+h*.5)])
 print('Pickup ring',sorted(suspects)[-4:])
 if not suspects:return None
 return max(suspects)[1:]
def demo(i):
 a=str(i)
 pt((0,'a',678,964),(1.35,'s',1480 if i==48 else 2030,190),(1.75,'s',1561,998),
    (6.11,'g',1923,35),(6.59,'g',2334,34),(7.13,'g',photo('guide')))
 for _ in range(4):
  pt((0,'g',1205,822,1196,173,124))
  time.sleep(.19)
 time.sleep(.9)
 point('last','g')
 choices=extract('g')
 print([(k[:22],b)for k,b in choices][-10:])
 label=next(b for k,b in choices if ('黑洞' in k or 'Black hole' in k) and k.startswith('23'))
 y0=(label[1]+label[3])//2
 x,top,right,bottom=min([b for k,b in choices if k in ('试用','Try')],key=lambda b:abs((b[1]+b[3])//2-y0))
 assert abs((top+bottom)//2-y0)<100
 pt((0,'g',(x+right)//2,(top+bottom)//2),(1.04,'b',photo('loading')))
 time.sleep(3.25)
 events(2)
 target=where_item(point(a+'spawn'))
 if not target:raise RuntimeError('Cannot see pickup')
 def guide(x,y):
  # Allow for 2D follow mode's default 18dp fingertip offset.
  guard('b')
  adb('shell','input','swipe',x,min(1043,y+42),x,min(y+39,1043),641)
 guide(*target)
 pt((.51,'b',photo('eating')),(1.29,'b',photo(a+'inventory')))
 for j in range(5):
  item=where_item(point('check'+str(j)))
  if not item:break
  guide(*item)
  time.sleep(.86)
 time.sleep(.28)
 density=int(re.findall(r'(\d+)',adb('shell','wm','density'))[-1])/160.
 sx=round(2400-60*density);sy=round(1080-24*density)
 print('slot',sx,sy,'density',density)
 pt((0,'b',sx,sy),(.42,'b',photo('aim')), (.93,'b',2,229),(1.37,'b',photo('blocked')),
    (1.7,'b',62,41),(2.19,'b',photo('cancel')), (2.53,'b',sx,sy),(2.95,'b',photo('ready')))
 def read(label):
  return np.array(Image.open(qa/(photo(label)+'.png')).convert('RGB'))
 def cancel_mark(image):
  return int((image[18:64,25:139].min(2)>160).sum())
 marks=[cancel_mark(read(key)) for key in ['aim','blocked','cancel','ready']]
 print('Cancel button',marks)
 if not (min(marks[0],marks[1],marks[3])>marks[2]+65):raise ValueError('Not in placement')
 valid=(976,395) if i==48 else (782,564)
 pt((0,'b',1038,508,*valid,745),(.96,'b',photo('warning')),(2.50,'b',photo('placed')),(4.04,'b',photo('suction')),(6.77,'b',photo('elapsed')))
 events(3)
 def dark(label):
  x,y=valid
  image=read(label)
  return (image[y-12:y+13,x-12:x+13].astype('f').mean()).round(1)
 print('Core and outside',*[dark(k)for k in ('ready','warning','placed','suction','elapsed')])
 if not (dark('placed')<dark('ready')-20 and dark('placed')<dark('elapsed')-20):raise ValueError('No vortex sequence')
 print('Trial finished',i)

if __name__=='__main__':
 if len(sys.argv)==1:pair()
 elif len(sys.argv)==2 and sys.argv[1] in ('40','48'):demo(int(sys.argv[1]))
 else:raise SystemExit('Expected a classic map ID (48, 40) or no arguments for the pair')
