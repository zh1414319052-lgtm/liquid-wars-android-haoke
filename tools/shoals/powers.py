# SPDX-License-Identifier: GPL-3.0-or-later
"""Use the public gallery, practice controls and real HUD. Same arguments as
emulate.py, followed by one target arena number, and one or more of
album, powers, active, placement, traps, reel and sample. Always keep emulator instance open.
"""
import time, json
from pathlib import Path
import numpy as np
import emulate as e
from emulate import tap,hold,swipe,check,rest,event,rgba,until,play,pause,home,isblue,error

BOOK=[20,21,22,7,0,1,2,3,4,5,6,8,9,10,11,12,13,14,15,16,17,18,19]
def on_book(v):
 return isblue(v,[1300,753,1715,848])>.51
def training(v):
 return play(v) and isblue(v,[33,134,175,195])>.02
def inspect():
 tap(255,972,.43)
 until('gallery',on_book)
def trial():
 tap(1476,798,.258)
def leave():
 hold(61,58,.327)
 until('paused',pause)
 tap(1884,795,.67)
 until('home',home)
def gallery():
 inspect()
 tap(2203,81,1.9)
 before=rgba('cabinet')
 swipe(875,523,1540,360,471)
 rest(.31)
 after=rgba('rotated')
 check(error(before,after)>4.,'Model viewer did not rotate')
 e.back()
 until('reset',on_book)
 e.back()
 until('home',home)
def showcase():
 inspect()
 tap(1927,799,.62)
 def viewer(v):return isblue(v,[96,952,319,1021])>.38
 for j,k in enumerate(BOOK[:4]):
  suffix='%02d'%k
  if j:tap(1377,79,.45)
  ui=until('timeline'+suffix,viewer)
  tap(1194,548,.39)
  clean=rgba('still'+suffix)
  check(not viewer(clean) and error(ui,clean)>2.,'UI not hidden')
  tap(1208,536,.29)
  tap(205,986,.72)
  early=rgba('motion'+suffix)
  rest(.63)
  later=rgba('later'+suffix)
  check(error(early,later)>.6,'No motion in close-up')
  tap(196,989,.267)
  tap(2055,81,.31)
  rgba('impact'+suffix)
  swipe(660,989,1774,989,473)
  rest(.32)
  other=rgba('seek'+suffix)
  tap(2249,83,.286)
  full=rgba('overview'+suffix)
  check(error(full,other)>6.,'Target and overview were not distinct')
  tap(1851,79,.26)
  swipe(1751,992,483,990,241)
  tap(2231,991,.397)
  tap(1252,579,.36)
  fresh=rgba('return'+suffix)
  check(not viewer(fresh),'Return still has controls')
  change=round(float(error(fresh,clean)),4)
  check(change<.21,'Seeking did not reproduce the same image '+str(change))
  event('closeup',k,change)
  print('Close-up',k,'return error',change,flush=True)
  tap(1264,523,.3)
  e.err()
 e.back()
 until('backbook',on_book)
 e.back()
 until('returned',home)
def practice(ids):
 records=[]
 for k in ids:
  start=time.monotonic()
  j=BOOK.index(k)
  inspect()
  if j>17:tap(2181,986,.173)
  if j:tap(round(218.25+115.5*(j-5 if j>17 else j)),986,.28)
  face=until('model%02d'%k,on_book)
  roi=face[51:201,99:253].astype(float)
  if records:check(min(error(roi,other) for other in records)>2.12,'Gallery item repeated')
  records.append(roi)
  trial()
  if k==22:
   aim=rgba('trial-aim')
   check(not training(aim),'Trial fired a vortex automatically')
   tap(803,545,.22)
  v=until('burst%02d'%k,training)
  if k in (3,8):
   if k==3:
    hold(2339,59,.73)
    tap(1200,538,.32)
   else:hold(1287,59,.32)
   rgba('target%02d'%k)
  rest(.19)
  later=rgba('echo%02d'%k)
  check(play(later),'Left game during trial')
  if k==22:
   rest(1.66)
   hold(2339,59,.74)
   rgba('vortex')
  leave()
  e.err()
  event('trial',k,round(error(v,later),3))
  print('Trial',j+1,'item',k,'complete in',round(time.monotonic()-start,1),'s',flush=True)
def lab():
 tap(2307,87,.367)
 opt=rgba('options')
 check(isblue(opt,[1821,882,2183,961])>.45,'Expected settings')
 tap(408,921,.514)
 return until('training',training)
def active():
 for j,k in enumerate(BOOK[:4]):
  before=lab()
  hold(103,245,.32)
  if k==22:
   hold(2339,59,.73)
   before=until('wide-ready',training)
  x=round(1980+115.5*j)
  def diff_at(im):return error(before[235:263,(x-51)//4:(x+51)//4],im[235:263,(x-51)//4:(x+51)//4])
  start=time.monotonic()
  tap(x,999,.217)
  if k==22:
   aiming=rgba('aim22')
   check(not training(aiming),'Did not enter aim mode')
   tap(803,545,.213)
  image=until('cast%02d'%k,lambda q:training(q) and diff_at(q)>7.)
  diff=diff_at(image)
  event('charged',k,round(time.monotonic()-start,3),round(float(diff),3))
  check(diff>7.,'No visible charge spent')
  if k==22:
   # Keep the same overview: all three probes must fit inside five
   # simulation seconds, including screen captures and touch dispatch.
   tap(x,999,.09)
   check(training(rgba('empty')),'No charges but opened selector')
   tap(103,245,.10)
   tap(x,999,.10)
   check(training(rgba('occupied')),'Allowed overlapping vortices')
   tap(2096,999,.11)
   check(training(rgba('escape')),'Cleanse during suction')
   rgba('fade22')
   rgba('wide22')
  else:
   rest(.066)
   rgba('fade%02d'%k)
   hold(2339,59,.694)
   rgba('wide%02d'%k)
  leave()
  e.err()
  print('Active',k,'visual delta',round(diff,1),flush=True)
def hold_frame(label,x,y,a,b,ms=1460,part=.73):
 # Capture a real touchscreen drag in flight, including the HUD and
 # simulator output. No test hooks and no changes to guest settings.
 e.guard()
 event('gesture',x,y,a,b,ms)
 with e.subprocess.Popen(['adb','-s',e.serial,'shell','input','swipe',*map(str,(x,y,a,b,ms))]) as driver:
  time.sleep(ms*.001*part)
  mid=rgba(label)
  check(driver.wait(timeout=8)==0,'Drag failed')
 return mid
def placement():
 lab()
 # The field owner must survive entry into the corners and release over them.
 hold_frame('lower',2036,915,2243,1014)
 check(training(rgba('lower-release')),'Skill triggered while dragging in')
 hold_frame('upper',1052,209,1316,41)
 check(training(rgba('upper-release')),'Left the field near ranks')
 swipe(2211,999,1872,722,358)
 check(training(rgba('from-skill')),'Could not drag out of skill')
 swipe(1170,439,61,58,391)
 check(training(rgba('cross-pause')),'Drag paused the game')
 leave()
 origin=lab()
 def arm(label):
  hold(2211,999,.29)
  a=rgba(label)
  check(not play(a) and e.light(a,22,10,30,20)>.055 and not e.final(a) and not pause(a),'No placement '+label)
  return a
 selector=arm('aim')
 tap(183,500,.24)
 miss=rgba('outside')
 check(not play(miss) and not pause(miss),'Outside release consumed charge')
 e.back()
 returned=until('after-back',training)
 def stock(a):return a[236:262,540:565]
 check(error(stock(origin),stock(returned))<4.,'Back consumed charge or failed to restore zoom')
 arm('again')
 hold_frame('bad-preview',1150,518,155,488,1540,.893)
 tap(89,59,.38)
 until('cancel',training)
 hold(2339,59,.79)
 wide=rgba('field')
 check(training(wide),'Full field')
 arm('full-select')
 hold_frame('move-ring',1310,570,803,545,1660,.67)
 current=until('placed',training)
 event('skill-delta',float(error(stock(wide),stock(current))))
 check(error(stock(wide),stock(current))>7.,'No charge used')
 rest(.67)
 rgba('warning')
 rest(.82)
 suction=rgba('suction')
 rest(.79)
 rgba('pull')
 rest(2.75)
 clear=rgba('elapsed')
 check(training(clear),'Lost hands-on round')
 hold(103,245,.28)
 arm('rearmed')
 tap(93,57)
 leave()
 check(training(suction),'Camera or controls missing')
 e.err()
 print('Drag in and out, pause, invalid, back, cancel, aiming, full-view cast and re-arm OK',flush=True)

def traps(r):
 lab()
 hold(2339,59,.875)
 checks=[]
 for j in range(2):
  hold(2327,876,.4)
  ready=rgba('choose'+str(j))
  x,y=r['points'][3+j]
  x=round(1200+(x-600)*1080./764)
  y=round(540+(y-360)*1080./764)
  y=round(max(306,min(874,y+(84 if y<540 else -84))))
  check(isblue(ready,[x-110,y-37,x+110,y+37])>.50,'Unavailable target')
  tap(x,y,.32)
  effect=rgba('ignite'+str(j))
  check(training(effect),'Lost the lab')
  checks.append(round(error(ready,effect),2))
  print('Rift',r['num'],j,'delta',checks[-1],flush=True)
  rest(.32)
  rgba('local'+str(j))
 check(min(checks)>2,'No observable local cast')
 leave()
 e.err()
def main():
 args=e.A
 e.pid0=e.guard()
 r=e.ro.ROWS[int(args.charts[0])]
 e.base=args.dest
 event('start',e.app,e.serial,e.pid0,args.charts)
 e.select(r,args.current,'home')
 tap(327,571,.35)
 routes=args.charts[1:]
 try:
  if 'album' in routes:gallery()
  if 'reel' in routes:showcase()
  if 'active' in routes:active()
  if 'placement' in routes:placement()
  if 'traps' in routes:traps(r)
  if 'powers' in routes:practice(BOOK)
  if 'sample' in routes:practice([20,11,19])
  event('complete',r['num'],routes)
 finally:
  e.manifest.close()
  e.err()
if __name__=='__main__':main()
