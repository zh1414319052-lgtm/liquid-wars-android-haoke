#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Guarded, visible MuMu checks for navigation and match settings.
Start at the lobby with 2 blue teams, seat 1, both item classes enabled,
120 s, 1000 per team, Standard with normal FX and the default palette.
Use 'setup' then 'reopen' on the same test profile, or 'tour 01-50'.
Both cases leave the emulator running. See emulate.py for ADB options.
No system controls, private game files, log clearing or injection.
"""
import numpy as np
import time, json
from PIL import Image
import emulate as e
from emulate import tap,hold,swipe,back,rgba,until,home,play,pause,final,isblue,error,check,rest,event,measure
a=e.A
def colour_button(v,box):
 # Primary buttons use the player's colour. For the extreme test we also
 # expect the purple high-contrast palette after a process restart.
 x,y,u,w=(round(q/4)for q in box)
 r,g,b=np.moveaxis(v[y:w,x:u],2,0)
 return max(isblue(v,box),np.mean((r>=178)&(r<=238)&(g>138)&(g<201)&(b>=226)))
def settings(v):return colour_button(v,[1836,895,2111,960])>.50
def pause(v):return colour_button(v,[1713,222,2064,299])>.51
def final(v):return colour_button(v,[1576,868,2015,945])>.44
def enter_opts(label):
 until(label+'-lobby',home)
 tap(2309,83)
 return until(label,settings)
def finish_opts():
 tap(2040,925)
 until('lobby',home)
def open_atlas():
 tap(590,446)
def internal(v):return v[43:172,31:564].astype('f')
def panel(v):return v[49:194,40:566].astype('f')
def atlas():
 # Check the two views across all five pages. The action uses the same
 # thumbnails verified independently at full size by emulate.select.
 open_atlas()
 pages=[]
 for j in range(5):
  v=rgba('map%d'%j)
  tap(2095,83,.34)
  notes=rgba('notes%d'%j)
  check(error(internal(v),internal(notes))>7,'No map notes on page '+str(j))
  for k in range(10):
   x,y=31+k%5*109,46+k//5*84
   check(error(v[y+3:y+44,x+4:x+101],notes[y+3:y+44,x+4:x+101])>5.,'Missing tactical card')
  pages.append(internal(notes))
  tap(1758,82,.36)
  same=rgba('return%d'%j)
  check(error(internal(v),internal(same))<1.7,'Map view changed on return')
  tap(1456,975,.29)
 check(min(error(v,w) for j,v in enumerate(pages) for w in pages[:j])>4.,'Duplicate atlas page')
 check(error(internal(rgba('cycled')),internal(reread(a.dest/'map0.png')))<1.7,'Map wrap failed')
 back()
 until('home',home)
 event('atlas-complete',50)
def reread(p):
 with Image.open(p) as f:return np.array(f.convert('RGB').resize((600,270),Image.Resampling.BOX))
def repeat(x,y,n):
 for _ in range(n):tap(x,y,.12)
def setup():
 until('initial',home)
 atlas()
 tap(820,665,.36)
 old=enter_opts('defaults')
 # Hard, purple, gentle FX, high contrast, 4,500 / 30 s / both item
 # groups off / sixth starting seat. Do not toggle audio.
 for x,y in [(995,304),(911,529),(679,683),(1021,688)]:tap(x,y,.25)
 repeat(2002,232,8)
 for y in (354,465,588):tap(2059,y,.21)
 repeat(2068,699,5)
 rest(.31)
 active=until('peak',settings)
 check(error(panel(active),panel(old))>1.7,'Options did not change')
 finish_opts()
 print('All fifty terrain and equipment cards. Peak settings stored.',flush=True)
def restore(path):
 # Always verify the session actually did persist before trying to restore.
 recent=enter_opts('restoring')
 check(error(panel(recent),panel(reread(path/'peak.png')))<2.7,'Unexpected settings before restoring')
 for x,y in [(674,304),(282,529),(679,683),(1021,688),(2045,232),(2045,465),(2045,588),(2045,699)]:tap(x,y,.21)
 repeat(2002,354,6)
 rest(.53)
 before=panel(reread(path/'defaults.png'))
 current=panel(until('restored',settings))
 result=error(current,before)
 event('settings',float(result))
 check(result<1.8,'Did not restore original options')
 finish_opts()
 tap(327,571)
def begin(n=0):
 if n:tap(327+123*(n-2),571,.21)
 tap(535,709,.6)
 return until('start',play,12)
def wait_for_end(stress=False):
 t=time.monotonic()
 for j in range(34):
  rest(1.64 if stress else 2.)
  shot=rgba('match%02d'%j)
  if final(shot) and not play(shot):
   (e.base/('match%02d.png'%j)).rename(e.base/'results.png')
   event('winner-screen',round(time.monotonic()-t,2))
   return shot
  if play(shot) and j in [0,2,4,6,8,15,23,31]:
   measure('lane' if j==4 else 'tick%02d'%j)
  check(play(shot),'Unexpected screen in battle')
 raise AssertionError('No result screen after 30 s of game time')
def reopen(path):
 active=enter_opts('reopened')
 b=reread(path/'peak.png')
 f=error(panel(active),panel(b))
 event('persisted',float(f))
 check(f<2.3,'Options did not persist')
 finish_opts()
 begin()
 swipe(1025,566,1397,493,347)
 back()
 v=until('pause',pause)
 # Open settings while paused. Android Back must return to the same panel.
 tap(1934,523)
 rgba('paused-settings')
 back()
 same=until('pause-back',pause)
 check(error(v,same)<.75,'Paused simulation moved')
 tap(1909,265,.49)
 until('resumed',play)
 hold(695,1005,.29)
 rest(1.37)
 measure('pursuit')
 hold(2339,59,.8)
 rgba('wide')
 rest(1.7)
 measure('swarm')
 wait_for_end(True)
 # Restart with the same layout and leave using the in-game pause panel.
 tap(1202,904,.72)
 until('restarted',play)
 hold(61,58)
 until('repaused',pause)
 tap(1897,796,.81)
 until('left',home)
 restore(path)
 print('Relaunch, max population, pause, resume, results, replay and restore OK',flush=True)
def tour(arenas):
 cur=a.current
 phase='home'
 e.base=a.dest
 first=enter_opts('options0')
 tap(2059,354,.26)
 until('timed',settings)
 finish_opts()
 for r in e.ro.selected(arenas):
  e.base=a.dest/r['tag'];e.base.mkdir(exist_ok=True)
  event('map',r['num'])
  e.select(r,cur,phase)
  cur=r['num']
  begin(r['sides'])
  swipe(1113,498,1377,531,343)
  hold(695,1005,.25)
  hold(2221,59,.16)
  hold(2221,59,.26)
  rgba('orders')
  hold(2339,59,.64)
  wait_for_end()
  e.err()
  phase='results'
  event('done',cur,phase)
  print(r['tag'],r['name'],phase,flush=True)
 tap(534,912,.83)
 e.base=a.dest
 enter_opts('at-end')
 repeat(2059,354,6)
 back()
 until('timed-off',home)
 tap(327,571)
if __name__=='__main__':
 e.pid0=e.guard()
 e.base=a.dest
 event('start',e.app,e.serial,e.pid0,a.charts)
 try:
  cmd=a.charts[0]
  if cmd=='setup':setup()
  elif cmd=='reopen':reopen(a.dest.parent/a.charts[1])
  elif cmd=='restore':restore(a.dest.parent/a.charts[1])
  elif cmd=='tour':tour(a.charts[1:])
  elif cmd=='atlas':atlas()
  else:raise ValueError(cmd)
  event('complete',cmd)
 finally:
  e.manifest.close()
  e.err()
