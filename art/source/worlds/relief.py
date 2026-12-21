# SPDX-License-Identifier: GPL-3.0-or-later
"""Triangulate closed coastlines, carve landforms and bake a continuous albedo.
Uses the original chart to guide relief detail, never displays a flat background.
"""
from catalogue import *
from patina import polish
import time,math,traceback,collections
import numpy as np,scipy.ndimage as nd,scipy.spatial as spatial,contourpy,shapely
from shapely.geometry import Polygon
from PIL import Image
W,H=1200,720
PX,PY=300,144
XB,YB=W+2*PX,H+2*PY
zz,xx=np.mgrid[-PY:H+PY,-PX:W+PX].astype('f')
def sat(x):return np.clip(x,0,1)
def smooth(u):
 x=sat(u);return x*x*(3-2*x)
def sample(mat,x,y):
 return nd.map_coordinates(mat,[y+PY,x+PX],order=1,mode='nearest')
def noise(size,aspect=1.0):
 v=int(YB/size)+3;u=int(XB/size/aspect)+3
 return nd.zoom(rng.standard_normal((v,u),dtype='f'),(YB/v,XB/u),order=3)
def texture(a,b,u):return a+(b-a)*u[...,None]
def rgb(c):return np.array(list(bytes.fromhex(c)),dtype='f')
def voronoi(spacing,u,v,width):
 p=rng.uniform([0,0],[XB,YB],size=(int(XB*YB/spacing**2),2))
 tree=spatial.cKDTree(p)
 a,_=tree.query(np.column_stack([(xx+PX+u).ravel(),(zz+PY+v).ravel()]),k=2,workers=1)
 delta=(a[:,1]-a[:,0]).reshape(xx.shape).astype('f')
 return np.exp(-delta/width),np.exp(-delta/width/4)
def segment(ring):
 base=np.array(ring.coords)[:-1]
 dd=np.roll(base,-1,axis=0)-base
 return np.concatenate([p+(np.arange(t)/t)[:,None]*v for p,v,t in zip(base,dd,np.maximum(1,np.ceil(np.linalg.norm(dd,axis=1)/10).astype(int)))])
def coastlines(field):
 shape=nd.gaussian_filter(-field,.91)
 shape[0,:]=shape[-1,:]=shape[:,0]=shape[:,-1]=-10
 contour=contourpy.contour_generator(x=xx[0,:],y=zz[:,0],z=shape,line_type='Separate')
 loops=sorted([shapely.simplify(Polygon(line),1.48,preserve_topology=True) for line in contour.lines(0) if len(line)>4],key=lambda q:-q.area)
 assert len(loops)>=2
 islands=[Polygon(loops[0].exterior.coords,[loops[1].exterior.coords])]+loops[2:]
 for poly in islands:
  assert poly.is_valid
  borders=[segment(r) for r in [poly.exterior]+list(poly.interiors)]
  x0,z0,x1,z1=poly.bounds
  grid=np.mgrid[x0:x1:10.,z0:z1:10.].reshape(2,-1).T
  grid+=rng.uniform(-3.6,3.6,grid.shape)
  grid=grid[shapely.contains_xy(poly.buffer(-3.),*grid.T)]
  # Keep the distant non-playable apron lighter.
  keep=(rng.random(len(grid))<.46)|((grid[:,0]>-130)&(grid[:,0]<1330)&(grid[:,1]>-55)&(grid[:,1]<775))
  grid=grid[keep]
  for turn in range(9):
   coords=np.concatenate(borders+[grid])
   tris=spatial.Delaunay(coords).simplices
   u,v,w=coords[tris].transpose(1,0,2);u-=w;v-=w
   tris=tris[np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])>1e-5]
   mid=coords[tris].mean(axis=1)
   tris=tris[shapely.contains_xy(poly,*mid.T)]
   a=np.concatenate([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]])
   a=np.sort(a,axis=1)
   counts=collections.Counter(a[:,0].astype('int64')*len(coords)+a[:,1])
   offset=0;stable=True
   # Insert a Steiner point only when the boundary is not yet constrained.
   for bi,b in enumerate(borders):
    n=len(b)
    bad=[j for j in range(n) if counts[(offset+min(j,(j+1)%n))*len(coords)+offset+max(j,(j+1)%n)]!=1]
    if bad:
     stable=False
     borders[bi]=np.insert(b,np.array(bad)+1,((b+np.roll(b,-1,axis=0))*.5)[bad],axis=0)
    offset+=n
   if stable:break
  assert stable,'coast does not match the sidewall'
  yield coords,tris[:,::-1],borders
def bake(r,target=GAME,workspace=OUT):
 global rng
 tag=r['tag'];n=r['id'];folder=workspace/tag
 st=time.time();rng=np.random.default_rng(9219+n*59)
 sea=np.pad(np.asarray(Image.open(folder/'pass.png')).astype(bool),((PY,PY),(PX,PX)))
 dist=(nd.distance_transform_edt(sea)-nd.distance_transform_edt(~sea)).astype('f')
 mass=nd.gaussian_filter(np.maximum(-dist,0),2)
 base,edge,rock,light,growth,metal=map(rgb,r['colors'])
 # Correlated forms, grit and long swells share a seed across the shoreline.
 low=noise(129);lo=noise(62);med=noise(27);fine=noise(11);tiny=noise(4.7);grain=noise(1.9)
 wind=noise(8,3.6);texel=rng.standard_normal(sea.shape,dtype='f')
 n1=.76*lo+.48*med+.23*fine+.19*tiny+.085*grain
 n2=.72*med+.44*fine+.26*tiny+.23*grain+.12*texel
 n3=.65*fine+.55*tiny+.36*grain+.2*texel
 weather=smooth((mass+2)/16.)
 relief=(.78+.18*n1)*weather*8.5 + 4.8
 relief+=smooth(mass/35)*(8.2+4*n1+1.3*n2+2*np.abs(med))
 relief+=smooth(mass/110)*(14.+9*low+5*lo+3*fine)
 out=np.maximum.reduce([-xx,xx-W,-zz,zz-H,xx*0])
 relief+=np.minimum(out*.18,32)
 chan=n in (7,11,14,19,23,28,32,34,35,36,37,40,43,50,54,55)
 stone=n in (5,15,25,29,33,35,43,48,50,53,54,58)
 sand=n in (1,6,9,13,18,24,27,39,42,45,51,52)
 cracked=n in (3,5,8,12,13,15,23,24,26,29,31,33,35,41,43,46,48,50,53,54,57,58,59)
 wood=n in (4,7,10,12,16,17,20,21,22,30,38,44,56)
 stars=n in (5,12,15,26,29,41,48,57,58)
 terrace=n in (1,9,17,18,24,27,28,36,42,45,51,52)
 ridge=np.sin(xx*.049+zz*.104+low*2.4+lo*.9+med*.5+.15*fine)
 if terrace:
  step=6 if n in (17,28,36) else 4.5
  relief=relief*.78+step*(np.floor(relief/step)+.5)*.22
  relief+=smooth(mass/30.)*ridge*3.
 if stone:relief+=np.maximum(0,2.*med+n1+3.*(med>.6))*weather
 if wood:relief*=.91
 if n==59:relief=7.+np.clip(relief*.23,1.,9.)
 else:relief+=smooth((mass-1)/14)*3.4+smooth(mass/7.)*2.1
 relief=np.minimum(72.,np.maximum(4.+weather*5,relief+.67*n3))
 lip=nd.gaussian_filter(dist,4.)
 relief*=1.-.44*sat(-np.gradient(lip,axis=0))*(1.-smooth(mass/43))
 # Solid mounting pads for art direction and secondary outposts.
 x0,z0=r['points'][8]
 radius=np.hypot(xx-x0,zz-z0)
 pad=float(np.clip(sample(relief,np.array([x0]),np.array([z0]))[0],16.,26.))
 relief+=(pad-relief)*(1.-smooth((radius-35.)/19.))
 capshine=smooth((18.-mass)/21)
 # Preserve micro-contrast of the previous cut stone and soil where possible.
 pic=Image.open(ASSETS/f'maps/{n}-image.png').convert('L')
 src=np.asarray(pic.resize((W-42,H-42),Image.Resampling.LANCZOS)).astype('f')
 src=src-nd.gaussian_filter(src,9.)
 original=np.pad(np.clip(src,-31,31),((PY+21,PY+21),(PX+21,PX+21)),mode='reflect')
 tone=.45+.139*n1+.17*low+.086*n2+.062*n3+.041*grain+.026*texel+.04*wind
 flecks=np.zeros_like(dist)
 if cracked:
  fault,bleed=voronoi(66 if n!=59 else 24,n1*(6. if n!=59 else .01),n2*(3. if n!=59 else .01),1.3)
  flecks=fault*sat(med+.57)
  tone+=-.13*bleed-.62*flecks+.16*np.roll(flecks,2,axis=0)
 if terrace:tone+=.11*ridge+.105*np.sin(relief*1.46+fine*.57)
 albedo=texture(rock,light,sat(tone+.22*capshine))
 albedo+=np.array([1.,1.,1.],dtype='f')*(original*.61+texel*5.5+grain*4.)[...,None]
 if wood or n in (8,9,19,36,39,41,42,55,59):
  lichen=smooth(.32*med+.22*fine+.18*tiny+.32*low+.06*texel+(.55 if wood else -.19))
  albedo=albedo*(1.-.68*lichen[...,None])+growth*lichen[...,None]*(.55+.11*tiny+.09*lo)[...,None]
 if stone or n in (3,26,41,57):
  albedo+=growth*(flecks*(.7 if n in (3,26,41,53) else .18))[...,None]
 albedo+=light*(.17*np.exp(-mass/3.7))[...,None]
 # Depressions and fractured lips catch less skylight.
 micro=nd.gaussian_filter(relief,5)-relief
 albedo*=1.-(.13*smooth(micro*.6+.03)+.07*smooth(-med+.07))[...,None]
 if n==59:
  # Separate stone courses and lichen in the city, not bare sand.
  gap=(((xx+np.floor(zz/8.)%2*8+n3*.2)%16)<.93)|((zz%8)<.85)
  albedo*=1.-(.25*gap)[...,None]
 # Distinct floor treatment. Recess edges with contact occlusion.
 shelf=1.-smooth((dist+n1*4+n3+3)/67.)
 coast=sat(.54*shelf+.15*np.exp(-np.maximum(dist,0)/9))
 k=.28+.111*low+.082*n1+.073*wind+.087*n2+.052*n3+.025*grain+.022*texel
 if sand:
  waves=np.cos(xx*.16-zz*.37+n1*2.1+low*4.+n2*.43)
  k+=waves*.056*sat(.68+lo)+ridge*.08
 elif wood:k+=.075*grain+.043*texel+.062*tiny
 elif chan:k+=.064*(np.sin(zz*.5+n1*3.)+.32*np.sin(zz*1.31+fine))
 k=sat(k+.57*coast)
 floor=texture(base,edge,k)
 floor+=np.array([1.,1.,1.],dtype='f')*(.32*original+1.65*texel+1.9*tiny)[...,None]
 if cracked:
  glow=flecks*sat(n1*.66+.16)
  if n in (3,26,41,53):
   floor+=growth*(glow*.84+.23*bleed*sat(med))[:,:,None]
  elif stars:floor+=growth*(.26*glow)[:,:,None]
  else:floor*=1.-(.34*glow)[...,None]
 if n in (31,46,57):
  dust=(np.sin(np.hypot(xx-x0,zz-z0)*.11+med*1.2)+1.)*.5
  floor+=metal*(.052*dust*sat(n2+.4))[:,:,None]
 if n==59:
  # Staggered flagstone paving and brass insets in the hidden city.
  jx=xx+np.floor(zz/12.)%2*11.5+n2*.68;jy=zz+n1*.73
  gap=((jx%23)<1.1)|((jy%12)<1.1)
  floor*=1.-(.33*gap*sat(.86+.41*med))[...,None]
  for u,v in [(94,161),(152,347),(372,560),(905,363)]:
   pat=(abs((xx-u)%180-90)<2)&(abs(zz-v)<13)
   floor+=metal*.14*pat[...,None]
 highlight=np.exp(-np.square((dist-3.-n3*.85)/1.35))*sat(.51+n2)
 floor+=(light if chan else edge)*(highlight*(.47 if chan else .26))[...,None]
 floor*=1.-(.25*(1.-smooth(dist/11.))+.115*(1.-smooth(dist/29)))[...,None]
 # Warm light along the ridges and wavelets around the clear shoals.
 if chan:
  floor+=light*(.067*sat(np.cos(dist*.76+fine)*2.-.4)*sat(n1+.68)*smooth(1.-(dist-5)/27))[...,None]
 elif sand:
  floor+=light*(.041*np.cos(zz*.29+xx*.12+lo*3.+n2*.66)*sat(lo+1))[...,None]
 if n==59 and not r.get('shoal'):
  for x,z in r['points'][4:6]:
   shade=smooth(1-abs(zz-z)/65.)*smooth(1-abs(xx-x)/192.)
   floor+=np.array([20,16,9],dtype='f')*shade[...,None]
   floor+=np.array([31,24,14],dtype='f')*(np.logical_and(abs(abs(zz-z)-36)<2,abs(xx-x)<172))[...,None]
 if n in (3,26,44,53):floor+=growth*(.14*coast*sat(med+.7))[:,:,None]
 if n==39:
  # Two wet wells connected by a shallow, sinuous pool over dunes.
  x=xx-660;z=zz-383-np.sin(xx*.016)*36.
  w=smooth((1.-np.hypot(x/318,z/92)+.116*n2)*6)
  floor=floor*(1.-w[...,None])+np.array([28,114,122],dtype='f')*w[...,None]*(.87+.15*wind)[...,None]
 polish(locals(),xx,zz,target)
 if r.get('shoal'):
  if r.get('shoal_id')==60:
   # Limestone, dark pandanus stands and dunes fade into transparent shallows.
   islet=texture(rgb('4d6849'),rgb('a6b958'),sat(.54+.16*lo+.13*med+.12*tiny+.062*texel))
   grove=smooth((mass-9+lo*7+tiny*4)/16.)*sat(.74+.26*low+.23*n2)
   sandbars=texture(rgb('b67952'),rgb('ffdead'),sat(.63+.14*low+.12*med+.076*n3+.051*grain+.061*texel))
   albedo=albedo*.32+.68*(sandbars+(islet-sandbars)*grove[...,None])
   shelf=1.-smooth((dist+3*n2)/52.)
   sh=texture(rgb('0a304b'),rgb('35b7ac'),sat(.16+.77*shelf+.12*lo+.06*wind+.06*n3))
   floor=floor*.55+.45*sh
  # A feathered cast shadow separates connected inlets from inland ridges.
  shadow=nd.gaussian_filter(np.roll(np.roll((dist<0).astype('f'),6,axis=0),9,axis=1),4.)
  floor*=1.-.17*shadow[...,None]
  # Darken the outer apron only. The highest banks frame the playable contour.
  albedo*=1.-.13*smooth((mass-46)/92)[...,None]
 im=np.where(sea[...,None],floor,albedo)
 # Keep two pixels of cap colour at the crests to prevent mip bleeding.
 im=np.where((dist<2)[...,None],albedo,im)
 Image.fromarray(np.clip(im,7,233).astype('uint8')).save(target/f'earth{tag}.webp',quality=92,method=5)
 vertices=[];triangles=[];cv=[];cf=[];colors=[];coasts=0
 for pts,ts,borders in coastlines(dist):
  coasts+=1
  triangles.extend((ts+len(vertices)).tolist())
  cap=sample(relief,*pts.T)
  vertices.extend(np.column_stack([pts[:,0],-pts[:,1],cap]).tolist())
  for border in borders:
   npts=len(border);first=len(cv)
   tangent=np.roll(border,-1,axis=0)-np.roll(border,1,axis=0)
   tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1.e-6)
   normal=np.column_stack([-tangent[:,1],tangent[:,0]])
   if sample(dist,*(border+normal*1.8).T).sum()<0:normal*=-1
   top=sample(relief,*border.T)
   a=sample(n2,*border.T);b=sample(n3,*border.T)
   rib=np.clip(.89+.22*b+.12*a,.45,1.25)*rng.uniform(.8,1.12,npts)
   amp=np.clip(.90+.085*a+.09*b+.073*sample(n1,*border.T),.5,1.19)
   layers=[(0,0,light*.9),(.16,1.3,light*.66+rock*.3),(.29,1.1,rock*.75+light*.13),(.74,1.55,rock*.81+edge*.13),(1.35,2.5,base*.58+rock*.32)]
   if terrace:layers=[(0,0,light*.86),(.22,1.6,light*.67),(.27,1.15,rock*.78),(.57,1.,rock*.16+light*.56),(.69,2.4,rock),(1.4,2.65,rock*.4)]
   for k,(depth,spread,colour) in enumerate(layers):
    at=border+normal*(spread*rib)[:,None]
    elev=top*(1-depth)+np.sin(depth*np.pi)*a*.43
    cv.extend(np.column_stack([at[:,0],-at[:,1],elev]).tolist())
    colors.extend((amp[:,None]*colour).tolist())
    if k:
     for i in range(npts):
      x1=first+(k-1)*npts+i;x2=first+(k-1)*npts+(i+1)%npts
      cf.append((x1,x2,x2+npts,x1+npts))
 cv=np.array(cv,dtype='f');cf=np.array(cf,dtype='i')
 c=cv[cf];mid=c.mean(axis=1)
 normals=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])
 normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-6)
 a=mid+normals*3;b=mid-normals*3
 flip=sample(dist,a[:,0],-a[:,1])<sample(dist,b[:,0],-b[:,1])
 cf[flip]=cf[flip,::-1]
 np.savez(folder/'land.npz',height=relief.astype('f'),distance=dist,cap=np.array(vertices,dtype='f'),triangles=np.array(triangles,dtype='i'),bank=cv,side=cf,ramp=np.clip(colors,0,255).astype('uint8'))
 print(tag,r['name'],coasts,'islands',len(triangles)+2*len(cf),'faces',round(time.time()-st,1),'s',flush=True)
if __name__=='__main__':
 failed=[]
 for region in chosen():
  try:bake(region)
  except Exception:
   traceback.print_exc();failed.append(region['tag'])
 if failed:raise SystemExit(str(failed))
