# SPDX-License-Identifier: GPL-3.0-or-later
"""Authoring data shared between Blender, Godot, tests, native game and handbook.
North-west chart origin. One projection unit represents W/1200 simulation cells.
"""
from pathlib import Path
from math import sin,cos,radians
import json,struct,sys
A=Path(__file__).resolve().parent
ROOT=A.parents[2]
ASSETS=ROOT/'app/src/main/assets'
BIN=ASSETS/'fjord'
GAME=ROOT/'app/fjord/worlds'
OUT=A/'build'
SOURCE=A/'scenes'
REPORT=ROOT/'docs/game/worlds'
for folder in [GAME,OUT,SOURCE,REPORT,BIN]:folder.mkdir(parents=True,exist_ok=True)
def lines(name):
 return [line for line in (A/(name+'.txt')).read_text(encoding='utf8').splitlines() if line and line[0]!='#']
def read():
 design={int(a[0]):a[1:] for line in lines('design') if (a:=line.split('|'))}
 rules={int(line[:2]):line.split('|') for line in lines('rules')}
 insights={int(a[0]):a[1:] for line in lines("briefs") if (a:=line.split("|"))}
 feats={int(a[0]):a[1:] for line in lines("feats") if (a:=line.split("|"))}
 openings={int(a[0]):a[1:] for line in lines("openings") if (a:=line.split("|"))}
 jewels={int(a[0]):a[1:] for line in lines("landmarks") if (a:=line.split("|"))}
 assert len(jewels)==len(set(v[0] for v in jewels.values()))==len(set(v[1] for v in jewels.values()))==59
 placements={int(line[:2]):line.split()[1:] for line in lines('placements')}
 data={}
 for row in lines('atlas'):
  spec,title,tool,danger,colors=row.split('|')
  n,family,landmark,kind,kit,trap=spec.split()
  i=int(n)
  name,tier,terrain,power,risk,tip=design[i]
  prize,test,name_en,test_en=feats[i]
  risk,risk_en,tip_en=insights[i]
  rule,cast,hint=rules[i]
  index,t,w,a,d,profile,rx,rz=rule.split()
  if i==2:
   points=[[177,305],[1060,381],[968,337],[688,546],[540,242],[688,546],[357,245],[478,481],[407,303]]
   degrees=[0,0]
  else:
   place=placements[i]
   points=[[int(v[:-2])*10,int(v[-2:])*10] for v in place[:-2]]
   degrees=list(map(int,place[-2:]))
  assert len(points)==9 and len(degrees)==2
  dims=[2000,1200] if i>=50 else [1200,720]
  vectors=[[round(cos(radians(x))*1024),round(sin(radians(x))*1024)] for x in degrees]
  data[i]=dict(id=i,tag=n,name=name,title=title,family=family,landmark=landmark,mission=int(kind),size=dims,
    kit=kit,trap=trap,tool=tool,danger=danger,colors=colors.split(),terrain=terrain,power=power,risk=risk,tip=tip,risk_en=risk_en,tip_en=tip_en,
    exhibit=jewels[i],opening=openings[i],prize=[prize,name_en],test=[test,test_en],cast=cast,hint=hint,cycle=int(t)*1000,warn=int(w)*1000,burst=int(a)*1000,span=int(d)*1000,
    profile=profile,radii=[int(rx),int(rz)],degrees=degrees,vectors=vectors,points=points)
 assert list(data)==list(range(1,60))
 assert len({row['kit'] for row in data.values()})==len({row['landmark'] for row in data.values()})==len(data)
 assert len({row["prize"][0] for row in data.values()})==len({row["prize"][1] for row in data.values()})==59
 assert len({row['trap'] for row in data.values()})==59
 return data
ALL=read()
def chosen(tokens=None):
 args=sys.argv[1:] if tokens is None else tokens
 out=[]
 for v in args:
  if v.startswith('-'):continue
  if '-' in v:
   a,b=map(int,v.split('-'))
   out+=list(range(a,b+1))
  elif v.isnumeric():out.append(int(v))
 return [ALL[i] for i in (out or list(ALL)) if i!=2]
def header(row):
 # 36 LE words, projected positions and Q10 direction vectors.
 d=[*row['size'],row['id'],row['mission'],row['cycle'],row['warn'],row['burst'],row['span'],int(row['profile']=='gate')]
 d+=sum(row['points'],[])+sum(row['vectors'],[])+row['radii']+[0,0]
 return struct.pack('<4s35i',b'ATW2',*d)
def publish():
 # Typed indices in GDScript keep game data readable even without importing JSON.
 (GAME/'index.gd').write_text('extends RefCounted\n# Generated from art/source/worlds.\nconst REGIONS := '+json.dumps([{}]+list(ALL.values()),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
 publish()
 print(sum(len(header(row)) for row in chosen()),'header bytes in',len(chosen()),'additional regions')
