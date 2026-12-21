#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate raw per-activity trials and generate relative-path records for release.
Example: python3 tools/shoals/field_report.py --apk path.apk --raw directory
--out archived-run --batch gallery1 gallery2. Calibration JSON has to exist as
batch-01-view.json through batch-50-view.json in the same raw directory.
"""
from pathlib import Path
from collections import defaultdict
import argparse,csv,shutil,hashlib,statistics,json,re
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/source/shoals'
META=ROOT/'docs/game/shoals'
VIEWS=['full','detail','duel','charge','melee','crowd','frost']
GAME=['path','edge','mechanism','hazard','lane','clash','current','junction','start','squads','gfull']
SAMPLES=['lane','clash','hazard','junction']
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(ok,label):
 if not ok:raise ValueError(str(label))
def read(p):return json.loads(p.read_text())
def write(p,content):p.write_text(json.dumps(content,indent=1,ensure_ascii=False)+'\n')
def run():
 parser=argparse.ArgumentParser()
 parser.add_argument('--apk',type=Path,required=True)
 parser.add_argument('--raw',type=Path,required=True)
 parser.add_argument('--out',type=Path,required=True)
 parser.add_argument('--batch',nargs='+',required=True)
 args=parser.parse_args()
 q=args.raw;dest=args.out;dest.mkdir(exist_ok=True,parents=True)
 apk=sha(args.apk)
 with (META/'atlas.csv').open(encoding='utf-8-sig')as f:atlas=list(csv.DictReader(f))
 runs={};log=[];evidence={};chips=[];worlds=[];timings=[];launch=[]
 for batch in args.batch:
  folder=q/batch
  info=(q/(batch+'-resources.log')).read_text()
  for k in (apk,'Game closed: no processes','including :fjord','kept running (PID','Private ADB server stopped','Exit 0'):
   check(k in info,(batch,k))
  text=(q/(batch+'-mumu.log')).read_text()
  launch.append(int(re.search(r'TotalTime: (\d+)',text)[1]))
  log.append(batch+'\n'+info)
  events=defaultdict(list);n=None
  for line in (folder/'events.jsonl').read_text().splitlines():
   ev=json.loads(line)
   if ev[1]=='map':n=ev[2]
   if n is None:continue
   events[n].append(ev)
   if ev[1]=='done':
    check(ev[2]==n and ev[3]=='paused',(n,ev))
    runs[n]=(batch,events[n])
    n=None
  check(n is None,(batch,n))
 check(sorted(runs)==list(range(1,51)),'Need 50 distinct tested maps')
 for n,(batch,events) in sorted(runs.items()):
  tag=f'{n:02d}';row=atlas[n-1]
  home=q/batch/tag
  check(row['number']==str(n) and any(e[1]=='drag' for e in events),tag)
  regions={};seen=[]
  landing=[e for e in events if e[1]=='card' and e[2]==tag]
  check(landing and landing[-1][3]<13,tag)
  match={e[2]:round(e[3],4)for e in events if e[1]=='projection'}
  check(set(match)==set(VIEWS),tag)
  for view in VIEWS:
   data=read(q/f'{batch}-{tag}-{view}.json')
   check(data['verdict']=='PASS' and not data['warnings'],(tag,view,data['warnings']))
   check(len(data['regions'])==6,view)
   for d in data['gameplay_checks']:
    p=Path(d['path'])
    check((home/p.name).is_file(),p.name)
    d['path']=p.name
    seen.append(p.stem)
   regions[view]=data
  check(sorted(seen)==sorted(GAME),(tag,seen))
  frames={k:read(home/(k+'-frames.json'))for k in SAMPLES}
  check(all(f['samples']>=5 and f['fps']>0 for f in frames.values()),tag)
  for k,f in frames.items():
   timings.append([tag,k,f['samples'],f['fps'],f['p95_ms'],f['worst_ms'],f.get('pss_kib')])
  fps=round(statistics.median(f['fps'] for f in frames.values()),2)
  mb=round(frames['lane']['pss_kib']/1024.,1)
  shots={};extra=['lobby','atlas','selected','pause']
  for k in VIEWS+GAME+extra:
   a=home/(k+'.png')
   check(a.stat().st_size>6400,a)
   shots[a.name]=sha(a)
  one=dest/tag;one.mkdir(exist_ok=True)
  keep=['current','crowd']
  if n in (1,2,20,49,50):keep=VIEWS+GAME
  for k in keep:
   f=home/(k+'.png');shutil.copyfile(f,one/f.name)
   check(sha(one/f.name)==shots[f.name],f)
  write(one/'field.json',dict(apk=apk,number=n,batch=batch,card_error=landing[-1][3],photo_error=match,hashes=shots,
    references={v:sha(ART/'build'/tag/('reference-'+v+'.png')) for v in VIEWS},views=regions,presentation=frames,events=events))
  worlds.append([tag,row['name'],row['preferred'],len(regions),len(seen),round(max(match.values()),3),fps,mb,batch])
  chips.append('| '+ ' | '.join([tag,row['name'],row['preferred'],f'[{len(regions)} + {len(seen)}]({tag}/field.json)',f'[操作]({tag}/current.png)',f'[六方]({tag}/crowd.png)',str(fps),str(mb)])+' |')
  print(tag,'PASS',round(max(match.values()),3),fps,mb,flush=True)
 (dest/'resources.txt').write_text('\n'.join(log))
 for name,names,rows in [('maps','map name teams reference_checks live_checks max_RGB_MAE median_fps pss_MiB batch',worlds),('frames','map phase samples fps p95_ms worst_ms pss_kib',timings)]:
  with (dest/(name+'.csv')).open('w',newline='',encoding='utf-8-sig')as f:
   out=csv.writer(f);out.writerow(names.split());out.writerows(rows)
 def stats(xs):return list(map(lambda x:round(x,3),[min(xs),statistics.median(xs),max(xs)]))
 summary=dict(apk=apk,batches=args.batch,cameras=sum(a[3] for a in worlds),live=sum(a[4]for a in worlds),measurements=len(timings),fps=stats([x[3] for x in timings]),worst=stats([x[5]for x in timings]),p95=stats([x[4]for x in timings]),pss_mib=stats([x[7] for x in worlds]),launch_ms=launch,max_error=max(x[5]for x in worlds))
 write(dest/'summary.json',summary)
 title=['# 逐图 MuMu 测试','','Android 独立试玩的 SHA-256 为 '+apk+'。','','逐图选择推荐阵营，检查选图卡片、地图全景、局部、两队交锋、布阵、战局全景、六队交锋、冻结，随后实战拖动、分队、切换视图、追击、暂停。每行的数字链接包含 7 个 Blender 同机位对比和 11 张带操作界面的游玩检查，以及所有原始截图的 SHA-256。图像链接指向直接截取的原图，操作截图取自对局途中，六方截图取自可查看的实时模拟机位。','','帧率为每张地图 4 个 SurfaceFlinger 样本窗口的中位数。内存为对战时 3D 进程的一次 PSS 采样。两个值均不代表整局或物理手机表现。','','[原始帧间隔统计](frames.csv) · [测试退出检查](resources.txt) · [汇总](summary.json)','','| 编号 | 地图 | 阵营 | 检查 | 游玩 | 混战 | 帧每秒 | PSS MiB |','|---:|---|---:|---:|---|---|---:|---:|']
 (dest/'逐图记录.md').write_text('\n'.join(title+chips)+'\n')
 print(summary)
if __name__=='__main__':run()
