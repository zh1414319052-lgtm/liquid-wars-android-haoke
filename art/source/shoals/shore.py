# SPDX-License-Identifier: GPL-3.0-or-later
"""Sculpt continuous edges first. Rasterise every physics map from the same shoreline."""
from roster import *
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import math,collections
W,H=1200,720
Y,X=np.mgrid[:H,:W].astype('f')
def smooth(z):
 u=np.clip(z,0,1)
 return u*u*(3-2*u)
plans={}
for s in lines('straits'):
 if s[0] in '+-':stack.append(s)
 else:
  stack=[]
  assert s not in plans
  plans[s]=stack
def brush(board,points,radius,curved=True):
 p=np.array(points,dtype=float)
 if curved and len(points)>2:
  a=np.arange(len(points))
  p=CubicSpline(a,p,bc_type='natural')(np.linspace(0,len(points)-1,(len(points)-1)*5+1))
 if len(p)==1:p=np.vstack((p,p))
 for start,end in zip(p[:-1],p[1:]):
  x,y=start
  dx,dy=end-start
  x0,y0=np.maximum(0,np.minimum(start,end)-radius-46).astype('i')
  x1,y1=np.minimum([W,H],np.maximum(start,end)+radius+47).astype('i')
  if x0>=x1 or y0>=y1:continue
  sl=np.s_[y0:y1,x0:x1]
  v=X[sl]-np.float32(x);u=Y[sl]-np.float32(y)
  t=np.clip((v*np.float32(dx)+u*np.float32(dy))/max(.0001,float(dx**2+dy**2)),0,1)
  d=np.hypot(v-np.float32(dx)*t,u-np.float32(dy)*t)
  np.maximum(board[sl],radius-d,out=board[sl])
def main(region):
 objs=region['points']
 main=np.full_like(X,-64.)
 for line in plans[region['plan']]:
  size,*pts=line.split()
  twice='*' in size
  straight='!' in size
  w=int(size.rstrip('!*o'))
  if 'o' in size:
   # Elliptic reef, or a segment swept through the specified angles.
   (cx,cy),(a,b)=map(xy,pts[:2])
   alpha,beta=map(int,pts[2:]) if len(pts)>2 else (0,360)
   path=[(cx+a*math.cos(math.radians(u)),cy+b*math.sin(math.radians(u))) for u in np.linspace(alpha,beta,max(4,round(abs(beta-alpha)/10)))]
   straight=True
  else:path=list(map(xy,pts))
  for copy in range(1+twice):
   pen=path if copy==0 else [[1200-x,720-y]for x,y in path]
   if w<0:
    mask=np.full_like(main,-64.)
    brush(mask,pen,-w,not straight)
    main=np.minimum(main,-mask)
   else:brush(main,pen,w,not straight)
 # The chart margin is physical rock. Caps near it recede in a broad, asymmetric arc.
 r=np.random.default_rng(218874+region['num']*331)
 def noise(length):
  h,w=math.ceil(H/length)+2,math.ceil(W/length)+2
  return nd.zoom(r.standard_normal((h,w),dtype='f'),(H/h,W/w),order=3)
 m=11*noise(48)+5.5*noise(23)+2.1*noise(10)+1.05*noise(4.1)+.64*noise(2.5)
 main=np.minimum(main,X-29-52*((Y-354)/358)**2)
 main=np.minimum(main,1171-X-52*((Y-367)/357)**2)
 main=np.minimum(main,Y-27-33*((X-601)/617)**2)
 main=np.minimum(main,692-Y-33*((X-596)/621)**2)
 carved=nd.gaussian_filter(main,5.)+m*.72
 for j,(x,y) in enumerate(objs):
  spoke=np.hypot(X-x,Y-y)
  if j==7:
   carved=np.minimum(carved,spoke-56.-m*.34)
  else:
   carved=np.maximum(carved,[63,56,56,46,46,41,41][j]-spoke+m*.37)
 carved=np.minimum(carved,np.minimum.reduce([X-13,1186-X,Y-12,707-Y]))
 if region['plan']=='current':
  # The foundry is cut on a 45-degree milling table. Large open ends
  # lead into the central high-voltage avenue; two outside routes bypass it.
  def panel(cx,cy,a,b,cut):
   u=np.abs(X-cx)-a;v=np.abs(Y-cy)-b
   return np.minimum(np.minimum(-u,-v),(-u-v-cut)*.70710678)
  carved=panel(600,360,571,328,122)
  for cx,cy,hw,hh,r0 in [(600,197,164,62,26),(242,200,57,83,43),(274,505,85,44,26),(63,355,86,27,18),(302,258,47,25,23),(372,46,41,79,23)]:
   for i in (0,1):
    east,south=(cx,cy)if not i else(1200-cx,720-cy)
    carved=np.minimum(carved,-panel(east,south,hw,hh,r0))

 sea=nd.gaussian_filter(carved,1.36)>0
 id,total=nd.label(sea)
 root=id[360,600]
 assert root>0
 unwanted=int(np.count_nonzero(sea&(id!=root)))
 sea=(id==root)
 labels,number=nd.label(~sea)
 small=np.bincount(labels.ravel())<520
 sea[small[labels]]=True
 dry=nd.distance_transform_edt(sea)
 # Eliminate hairline connections without adding a fictitious, rectangular fence.
 spine=nd.label(dry>=15)[0]
 keep=spine==spine[360,600]
 detached=sea&(nd.distance_transform_edt(~keep)>22)
 unwanted+=int(detached.sum())
 sea[detached]=False
 conn=nd.label(sea)[0]
 sea=conn==conn[360,600]
 cuts=nd.label(~sea)[0]
 sea[np.bincount(cuts.ravel())[cuts]<690]=True
 sea=nd.gaussian_filter(sea.astype('f'),2.1)>.5
 assert nd.label(sea)[1]==1
 dist=nd.distance_transform_edt(sea)-nd.distance_transform_edt(~sea)
 enough=[round(float(dist[z,x])) for x,z in objs]
 assert min(enough[:7])>=29 and enough[7]<-41,(region['num'],enough)
 return sea,dist,unwanted
def draw(r,sea,seats,folder,margin=False):
 rgb=np.zeros((H,W,3),dtype='u1')
 rgb[:]=[27,34,53]
 rgb[sea]=[64,126,136]
 img=Image.fromarray(rgb)
 d=ImageDraw.Draw(img)
 for i,(x,y) in enumerate(r['points']):
  rad=19 if i<3 else 11
  c=['#ffc654','#ffe5ba','#ffe5ba','#ff554f','#ff554f','#6cf6a2','#6cf6a2','#ffffff'][i]
  d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=c)
 for k,(x,y) in enumerate(seats):
  d.ellipse((x-23,y-23,x+23,y+23),outline='#f5f3ef',width=5)
  d.text((x-3,y-7),str(k+1),fill='#ffffff')
 img.save(folder/'plan.png')
def terrain(r):
 folder=OUTPUT/r['tag'];folder.mkdir(exist_ok=True)
 sea,dist,trimmed=main(r)
 draw(r,sea,[],folder)
 Image.fromarray(sea.astype('uint8')*255).save(folder/'pass.png')
 area=int(sea.sum())
 print(r['num'],area,trimmed,'trimmed',nd.label(~sea)[1]-1,'islands',flush=True)
 return sea,dist
if __name__=='__main__':
 for region in selected():terrain(region)
