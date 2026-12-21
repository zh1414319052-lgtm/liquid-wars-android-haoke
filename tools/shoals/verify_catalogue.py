#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit terrain, spawn layouts, collision, view references and game assets as a set."""
from pathlib import Path
import hashlib,json,sys,struct,collections,csv,math
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'art/source/shoals'))
from roster import *
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def image(path,size):
 with Image.open(path) as im:
  assert im.size==size,(path,im.size)
  im.verify()
def run():
 records=[];problems=[]
 def require(n,condition,msg):
  if not condition:problems.append('%02d: %s'%(n,msg))
 assert sorted(ROWS)==list(range(1,51))
 assert collections.Counter(r['sides'] for r in ROWS.values())=={i:10 for i in range(2,7)}
 assert len(set((r['hazard'],r['art'])for r in ROWS.values()))==50
 for field in ('plan','name','title','key'):
  assert len(set(r[field]for r in ROWS.values()))==50,field
 cues=json.loads((HERE/'cues.json').read_text())
 gd=json.loads((GFX/'roster.gd').read_text().split('const ARENAS:=')[1].splitlines()[0])
 for n,r in ROWS.items():
  tag=r['tag'];folder=OUTPUT/tag
  v=json.loads((folder/'sites.json').read_text())
  m=json.loads((SCENES/(tag+'.json')).read_text())
  art=GFX/('bay'+tag+'.glb');light=GFX/('earth'+tag+'.webp')
  collision=RULES/('bay'+tag+'.bin');blend=SCENES/(tag+'_'+r['name']+'.blend')
  require(n,m['name']==r['name'] and m['id']==n and m['key']==r['key'],'wrong scene')
  require(n,m['camera']=='orthographic' and m['tilt']==90,'angled camera')
  require(n,blend.stat().st_size>300000 and art.stat().st_size>120000,'incomplete art')
  require(n,m['geometry_sha256']==digest(art),'changed GLB')
  require(n,m['terrain_sha256']==digest(light),'changed lightmap')
  require(n,m['collision_sha256']==digest(collision)==cues[str(n)]['bin'],'changed collision')
  require(n,gd[n]['sites']==v['sites'] and gd[n]['stills']==cues[str(n)],'different roster')
  require(n,gd[n]['hazard']==r['hazard'] and gd[n]['art']==r['art'],'wrong tool/rift')
  require(n,gd[n]['points']==r['points'] and gd[n]['tip']==r['tip'],'wrong map notes')
  for j in range(2):
   xyz=m['pivots']['Charm'+str(j)]['position']
   require(n,[xyz[0],xyz[2]]==r['points'][5+j],'misplaced gear')
  image(light,(3600,2016))
  image(GFX/'tools'/(tag+'.png'),(208,208))
  image(GFX/'cards'/(tag+'.webp'),(540,243))
  image(GFX/'radar'/(tag+'.png'),(400,240))
  for key in ('full','detail','duel','charge','crowd','melee','frost'):
   image(folder/('reference-'+key+'.png'),(1600,720))
   if key in ('full','detail'):continue
   s=json.loads((folder/(key+'.json')).read_text())
   snap=cues[str(n)][key]
   require(n,s[3]==n and s[9]==snap[0] and s[18]>0 and s[63]+2*s[18]==len(s),'outdated '+key+' sample')
   if key=='frost':require(n,s[2]==6 and s[52]>0,'missing freeze')
   if key=='duel':require(n,s[2]==2 and s[23]>0,'missing live contact')
  w,h=v['extent'];raw=collision.read_bytes()
  require(n,len(raw)==512+w*h//4,'mask length')
  head=struct.unpack('<4s127i',raw[:512])
  require(n,head[0]==b'SHL1' and list(head[1:4])==[w,h,n] and head[5]==r['hazard'] and head[6]==r['art'],'mask header')
  field=np.unpackbits(np.frombuffer(raw,dtype='u1',count=w*h//8,offset=512),bitorder='little').reshape((h,w))
  require(n,int(w*h-field.sum())==v['area']>v['old_area'],'area gain')
  def free(p):return field[round(p[1]*h/720),round(p[0]*w/1200)]==0
  require(n,all(free(p) for p in r['points'][:7]) and not free(r['points'][7]),'blocked feature')
  worst=0.;closest=9000
  for count in range(2,7):
   obj=v['sites'][str(count)]
   require(n,len(obj['seats'])==count and all(free(p) for p in obj['seats']+obj['supplies']),'spawn in wall')
   worst=max(worst,obj['spread'])
   closest=min(closest,min(obj['nearest']))
  require(n,worst<=.05,'unequal opening')
  records.append(dict(number=n,name=r['name'],preferred=r['sides'],kit=r['kit'],hazard=r['trap'],mode=r['hazard'],item=r['art'],route=r['plan'],width=w,height=h,old_area=v['old_area'],open_area=v['area'],area_ratio=round(v['area']/v['old_area'],3)if v['old_area']else None,worst_percent=round(worst*100,2),closest=round(closest,1),tris=m['triangles'],axis=m['axis'],blend_sha256=digest(blend),glb_sha256=digest(art),collision_sha256=digest(collision),map_sha256=digest(light)))
 for field in ('glb_sha256','blend_sha256','collision_sha256','map_sha256'):
  assert len(set(k[field]for k in records))==50
 if problems:raise ValueError(problems)
 REPORT.mkdir(parents=True,exist_ok=True)
 with (REPORT/'atlas.csv').open('w',encoding='utf-8-sig',newline='') as out:
  writer=csv.DictWriter(out,fieldnames=records[0].keys());writer.writeheader();writer.writerows(records)
 print('50 charts, 250 opening formations, 350 camera references OK')
 print('worst spread %',max(k['worst_percent']for k in records),'shortest',min(k['closest']for k in records))
 ratios=[k['area_ratio']for k in records if k['area_ratio']]
 print('old/new ratio count',len(ratios),'min median max',min(ratios),np.median(ratios),max(ratios),'triangles',sum(k['tris']for k in records))
 print('Unique nouns',len(set(k['kit']for k in records)),len(set(k['hazard'] for k in records)))
if __name__=='__main__':run()
