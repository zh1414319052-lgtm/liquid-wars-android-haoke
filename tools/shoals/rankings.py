#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent analysis of the scoreboard seen by a player at 2400x1080.
Check that each opening badge occurs once in the results, bars descend and
the winner's title matches the leading team. This is not OCR. Raw pixel
measurements complement (but do not replace) exact native score checks.
"""
from pathlib import Path
import argparse,hashlib,json,statistics,sys
import numpy as np
from PIL import Image
import league
def check(ok,why):
 if not ok:raise ValueError(why)
def digest(path):
 with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):
 with Image.open(path)as im:
  check(im.size==(2400,1080),path)
  return np.asarray(im.convert('RGB')).astype(np.int16)
def palette(accessible):
 source=league.ROOT/'app/fjord/shoals/waters.gd'
 values=json.loads(source.read_text().split('const PALETTE%d='%int(accessible))[1].splitlines()[0])
 if accessible:values[0],values[4]=values[4],values[0]
 return np.array([list(bytes.fromhex(c)) for c in values],dtype=np.int16)
def analyse(folder,count,limit=False):
 original=folder/'start.png'
 final=folder/'results.png'
 colors=palette(limit)[:count]
 light=colors+(255-colors)*.52
 a=read(original)
 v=read(final)
 def badge(frame,x,y):
  pixel=np.median(frame[y-4:y+4,x-4:x+4],axis=(0,1))
  err=np.max(abs(light-pixel),axis=1)
  check(err.min()<5,(folder,'unidentified badge',x,y,pixel.tolist()))
  return int(err.argmin())
 start=[badge(a,round(1231.5+174*(j-count*.5)),58) for j in range(count)]
 check(start==list(range(count)),(folder,'opening',start))
 podium=[];lengths=[]
 for i in range(count):
  y=207+99*i
  j=badge(v,1291,y)
  podium.append(j)
  band=v[y-3:y+3,1477:1931]
  coloured=np.mean(np.max(np.abs(band-colors[j]),axis=2)<6,axis=0)>.5
  lengths.append(int(coloured.sum()))
 check(sorted(podium)==start,(folder,'missing team'))
 check(all(a>=b-1 for a,b in zip(lengths,lengths[1:])),(folder,'score order',lengths))
 title=v[154:310,237:903]
 ink=int(np.sum(np.max(np.abs(title-colors[podium[0]]),axis=2)<5))
 white=int(np.sum(title.min(axis=2)>215))
 draw=lengths[0]-lengths[1]<2 and white>2100 and ink<450
 check(draw or (lengths[0]>=449 and ink>1400),(folder,'winner text or bar wrong',lengths,ink,white))
 return dict(teams=count,order=[q+1 for q in podium],bar_pixels=lengths,winner=None if draw else podium[0]+1,
             title_pixels=white if draw else ink,opening_sha256=digest(original),result_sha256=digest(final))
def tour(dest):
 catalogue=league.charts()
 res={}
 for ev in map(json.loads,(dest/'events.jsonl').read_text().splitlines()):
  if ev[1]=='map':
   n=ev[2];check(n not in res,n)
   res[n]={}
  if ev[1]=='card':
   check(int(ev[2])==n and ev[3]<13,ev)
   res[n]['card_error']=round(ev[3],4)
  if ev[1]=='winner-screen':
   res[n]['seconds_until_detected']=ev[2]
  if ev[1]=='done':
   check(ev[2]==n and ev[3]=='results',ev)
   check(set(res[n])=={'card_error','seconds_until_detected'},n)
   res[n].update(analyse(dest/f'{n:02d}',catalogue[n][0]))
 check(set(res)==set(catalogue) and all('order'in v for v in res.values()),'partial tour')
 return res
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('folder',type=Path)
 parser.add_argument('--peak',action='store_true')
 parser.add_argument('--out',type=Path)
 a=parser.parse_args()
 v=analyse(a.folder,6,True)if a.peak else tour(a.folder)
 if a.out:a.out.write_text(json.dumps(v,indent=2)+'\n')
 print('verified',v if a.peak else len(v))
