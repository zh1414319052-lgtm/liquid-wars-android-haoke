# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure solid pixels only, and require a separate silhouette match.
Usage: --input folder populated by the engine's metal_check.gd."""
from pathlib import Path
import numpy as np, json, sys
from PIL import Image
def stat(ref,now):
 a,b=[np.asarray(Image.open(p).convert('RGBA'),np.float32)for p in [ref,now]]
 x,y=a[:,:,3]>128,b[:,:,3]>128
 common=(a[:,:,3]>250)&(b[:,:,3]>250)
 match=int((x&y).sum())/max(1,int((x|y).sum()))
 cols=[m[:,:,:3][common]for m in (a,b)]
 l,r=[m@np.array([.2126,.7152,.0722])for m in cols]
 assert min(x.sum(),y.sum())>a.shape[0]*a.shape[1]*.19
 return dict(iou=round(match,4),base=round(float(l.mean()),2),engine=round(float(r.mean()),2),
             delta=round(float((r-l).mean()),2),mae=round(float(abs(r-l).mean()),2),
             levels=[round(float(v),2)for v in (np.percentile(r,[10,50,90])-np.percentile(l,[10,50,90]))])
if __name__=='__main__':
 root=Path(__file__).resolve().parents[2]/'app/fjord/shoals/icons'
 folder=Path(sys.argv[1])
 scores=[stat(root/f'{i:02d}.png',folder/f'{i:02d}.png')for i in range(23)]
 (folder/'match.json').write_text(json.dumps(scores,indent=1))
 print('IoU min',min(s['iou']for s in scores),'mean Y diff',np.mean([s['delta']for s in scores]),'mean Y abs err',np.mean([s['mae']for s in scores]))
 print('Y deltas',[s['delta'] for s in scores])
 print('largest deviation',max(enumerate(scores),key=lambda s:abs(s[1]['delta'])))
 assert all(s['iou']>=.944 and abs(s['delta'])<9.6 and s['mae']<18. for s in scores)
