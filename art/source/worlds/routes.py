# SPDX-License-Identifier: GPL-3.0-or-later
"""Expand original collision silhouettes. Honour protected corridors even with both locks shut."""
import json,math,time,sys
import numpy as np
from PIL import Image,ImageDraw
import scipy.ndimage as nd,scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from catalogue import *
X,Z=1200,720
zz,xx=np.mgrid[0:Z,0:X].astype('f')
def distance(mask):
 return (nd.distance_transform_edt(mask)-nd.distance_transform_edt(~mask)).astype('f')
def noise(rng,size):
 ny,nx=[int(d/size)+3 for d in (Z,X)]
 return nd.zoom(rng.standard_normal((ny,nx),dtype='f'),(Z/ny,X/nx),order=3)
def ellipse(p,r):
 x,z=p;return np.hypot(xx-x,zz-z)-r
def box(p,axis,rx,rz):
 x,z=p;u,v=axis
 s=(xx-x)*u/1024+(zz-z)*v/1024
 t=(zz-z)*u/1024-(xx-x)*v/1024
 return s,t,np.maximum(abs(s)-rx,abs(t)-rz)
def walkway(fee,stops):
 # A least-disturbance centre line favours existing channels. Straight lines
 # are only cut through rock where an authored route actually needs them.
 tile=8
 grid=fee[tile//2::tile,tile//2::tile]
 h,w=grid.shape; ids=np.arange(h*w).reshape(h,w)
 rows=[];cols=[];costs=[]
 for x,z,r in [(1,0,1),(0,1,1),(1,1,1.414),(-1,1,1.414)]:
  a=ids[max(0,-z):h-max(0,z),max(0,-x):w-max(0,x)].ravel()
  b=a+z*w+x
  rows.extend((a,b));cols.extend((b,a))
  c=(grid.ravel()[a]+grid.ravel()[b])*r
  costs.extend((c,c))
 g=sp.csr_matrix((np.concatenate(costs),(np.concatenate(rows),np.concatenate(cols))),shape=(h*w,h*w))
 nodes=[v//tile*w+u//tile for u,v in stops]
 _,parents=dijkstra(g,directed=True,indices=nodes[:-1],return_predecessors=True)
 path=[]
 for i,end in enumerate(nodes[1:]):
  j=end; chain=[]
  while j!=nodes[i]:
   assert j>=0
   chain.append([j%w*tile+tile//2,j//w*tile+tile//2])
   j=parents[i,j]
  path+=[stops[i]]+chain[::-1]
 path.append(stops[-1])
 return nd.gaussian_filter1d(np.array(path,dtype='f'),1.5,axis=0,mode='nearest').round().astype(int).tolist()
def disks(route):
 p=Image.new('L',(X,Z));d=ImageDraw.Draw(p)
 d.line(list(map(tuple,route)),1,1)
 return nd.distance_transform_edt(np.asarray(p)==0).astype('f')
def connectivity(m,points,clearance):
 safe=nd.distance_transform_edt(m)>clearance
 labels,n=nd.label(safe)
 room=[int(labels[z,x]) for x,z in points]
 return len(set(room))==1 and room[0]!=0
def clean(m,here,fill):
 x,z=here
 # Isolate only connected terrain. Remove needle tips smaller than a nav tile.
 m=nd.binary_closing(nd.binary_opening(m,iterations=6),iterations=4)
 m=nd.gaussian_filter(m.astype('f'),1.6)>.5
 labels,_=nd.label(m);assert labels[z,x]
 m=labels==labels[z,x]
 labels,_=nd.label(~m)
 return m|(np.bincount(labels.ravel())[labels]<fill)
def scale_mask(water,w,h):
 if w==X:return water
 return np.asarray(Image.fromarray(water).resize((w,h),Image.Resampling.NEAREST))
def make(r):
 n=r['id'];tag=r['tag']
 st=time.time()
 rng=np.random.default_rng(n*522+1747)
 src=Image.open(ASSETS/f'maps/{n}-map.png').convert('RGBA').getchannel('A')
 raw=np.array(src)<=3
 border=21
 inside=np.zeros((Z,X),bool)
 inside[border:-border,border:-border]=np.array(Image.fromarray(raw).resize((X-2*border,Z-2*border),Image.Resampling.BILINEAR))
 source=distance(inside)
 cloud=noise(rng,43);spark=noise(rng,14)
 shape=nd.gaussian_filter(source,5)-float(np.clip((raw.mean()-.59)*50,-4,12))+cloud*4.5+spark*1.7
 rim=np.minimum(np.minimum(xx,X-xx),np.minimum(zz,Z-zz))-19-abs(cloud*7)-abs(spark*2)
 if n>=50:shape+=({55:6,56:9,59:8,58:3,57:3}.get(n,1))
 if n==44:shape+=6
 # Follow the individual ridge/spill/shortcut outlines approved for each terrain.
 strokes=next(line[3:] for line in lines("sculpt") if line.startswith(tag)).split('|')
 for stroke in strokes:
  width,*pts=stroke.split()
  curve=[(int(pt[:-2])*10,int(pt[-2:])*10) for pt in pts]
  assert len(curve)>1 and all(0<=u<X and 0<=v<Z for u,v in curve)
  trail=disks(curve)+cloud*3.+spark*2.5
  if width.startswith('+'):shape=np.maximum(shape,int(width)-trail)
  else:shape=np.minimum(shape,trail+int(width))
 shape=np.minimum(shape,rim)
 a,b,sun,moon,p,q,tool,rush,hero=r['points']
 # Keep the two entrances readable. Sculpt the landmark's own supporting shelf.
 near=ellipse(hero,67 if n not in (49,55,59) else 77)
 shape=np.minimum(shape,near+13.-spark*1.9)
 fee=1+np.clip((37-shape)*.048,0,7)+np.maximum(0,-rim+44)*.76+np.maximum(0,30-near)*.78
 gate=r['profile']=='gate';rx,rz=r['radii']
 sides=[];shut=np.zeros_like(inside)
 necks=np.full_like(xx,1e4)
 for j,spot in enumerate((p,q)):
  u,v,local=box(spot,r['vectors'][j],rx,rz)
  shut|=local<2
  sides.append((u,v,local))
  if gate:
   neck=np.maximum(abs(u)-rx-10,abs(abs(v)-rz-11)-20)
   necks=np.minimum(necks,neck)
 # Ensure reachability of both objective markers from an always-open road.
 avoid=fee+np.where(gate&(necks<36),38.,0.)
 if gate:
  for u,v,local in sides:avoid+=np.where(local<57.,60.,0.)
 # Keep kit on the near flank. Each path bends through different terrain.
 upper,lower=sorted([tool,rush],key=lambda k:k[1])
 l1,l2=sorted([sun,moon],key=lambda k:k[1])
 sign=1 if a[0]<b[0] else -1
 for k,(wp,site,spot) in enumerate([(upper,l1,p),(lower,l2,q)]):
  lane=[a,wp]+sorted([spot,site],key=lambda k:sign*k[0])+[b]
  path=walkway(fee,lane)
  rd=disks(path)
  width=[36,34,40,31,38][(n+k*2)%5]
  shape=np.maximum(shape,width-rd+2.5*cloud)
  if k==0:
   fee=fee+np.clip((98-rd)*.11,0,7)
 # Avoid closing both routes to any objective or supply when gates switch.
 safe_sites=[a,b,sun,moon,tool,rush]
 service=np.zeros_like(inside)
 if gate:
  net=set([0]);edges=[]
  while len(net)<6:
   _,i,j=min((math.dist(safe_sites[i],pt),i,j) for i in net for j,pt in enumerate(safe_sites) if j not in net)
   path=walkway(avoid,[safe_sites[i],safe_sites[j]])
   service|=disks(path)<29;net.add(j)
  shape=np.maximum(shape,np.where(service,6.,-1e4))
  shape=np.minimum(shape,necks)
  for u,v,local in sides:
   shape=np.maximum(shape,np.minimum(rx+30-abs(u),rz-7-abs(v)))
   # Short abutments hide the ends of the moving mesh inside the banks.
   shape=np.minimum(shape,np.maximum(abs(u)-rx+2,abs(abs(v)-rz-10)-12))
 else:
  for j,(u,v,local) in enumerate(sides):
   shape=np.maximum(shape,(.83-np.hypot(u/rx,v/rz))*62)
 # Deepen the bends away from the principal routes.
 for i,(point,radius) in enumerate(zip(safe_sites,[66,66,73,58,43,43])):
  shape=np.maximum(shape,-ellipse(point,radius)+2*spark)
 shape=np.minimum(shape,near+9.-cloud*2.5)
 shape=np.minimum(shape,rim)
 water=clean(shape>0,a,480)
 for k in range(3):
  if connectivity(water & ~shut if gate else water,safe_sites,15):break
  if not gate:raise RuntimeError((n,'broken main'))
  shape=np.maximum(shape,np.where(service,7.,-1e4))
  shape=np.minimum(shape,near+16.)
  shape=np.minimum(shape,rim)
  water=clean(shape>0,a,380)
 assert connectivity(water,safe_sites+[p,q],14), (n,'open')
 assert connectivity(water & ~shut if gate else water,safe_sites,14), (n,'closed')
 assert water[0].sum()+water[-1].sum()+water[:,0].sum()+water[:,-1].sum()==0
 assert not water[hero[1],hero[0]]
 assert distance(water)[hero[1],hero[0]]<-36
 w,h=r['size']
 native=scale_mask(water,w,h)
 assert native.sum()>raw.sum(),(n,water.mean(),raw.mean())
 binary=header(r)+np.packbits((~native).ravel(),bitorder='little').tobytes()
 (BIN/f'world{tag}.bin').write_bytes(binary)
 folder=OUT/tag;folder.mkdir(exist_ok=True)
 Image.fromarray(water).save(folder/'pass.png')
 marks=Image.new('RGB',(X,Z),'#664946')
 marks.paste('#25394e',mask=Image.fromarray(inside))
 marks.paste('#dfc985',mask=Image.fromarray(water&inside))
 marks.paste('#6ebf94',mask=Image.fromarray(water&~inside))
 draw=ImageDraw.Draw(marks)
 for ix,(pt,col) in enumerate(zip(r['points'],['#006a6c','#df4242','#ffe423','#ce5ab1','#ed483c','#ed483c','#feba42','#55bcff','#282029'])):
  x,z=pt;rad=[43,43,57,47,32,32,21,21,39][ix]
  if ix in (4,5):
   c,s=r['vectors'][ix-4]
   draw.polygon([(x+(i*rx*c-j*rz*s)/1024,z+(i*rx*s+j*rz*c)/1024) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],fill=col)
  else:draw.ellipse((x-rad,z-rad,x+rad,z+rad),fill=col)
  draw.text(pt,str(ix),'#000000' if ix in (2,6,7) else '#ffffff',anchor='mm',font_size=28)
 marks.resize((600,360),Image.Resampling.LANCZOS).save(folder/'proof.png')
 tests=dict(id=n,name=r['name'],opened=int(native.sum()),previous=int(raw.sum()),factor=round(float(native.sum()/raw.sum()),3),
  ratio=round(float(native.mean())*100,2),shut=gate,footprint=[int(np.sum((s[2]<=0)&water)) for s in sides],
  retained=round(float((~water&~inside).sum()/max(1,(~inside).sum()))*100,2))
 (folder/'routes.json').write_text(json.dumps(tests,ensure_ascii=False))
 print(tag,r['name'],tests['ratio'],'%',tests['factor'],'x',tests['retained'],'%',round(time.time()-st,1),'s',flush=True)
if __name__=='__main__':
 import traceback
 publish()
 failed=[]
 for r in chosen():
  try:make(r)
  except Exception:
   traceback.print_exc()
   failed.append(r['tag'])
 if failed:raise SystemExit('Check '+str(failed))
