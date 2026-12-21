"""Fjord level art. One landscape drives the native binary mask, hero mesh and sea materials.
Run from this directory with Python 3.12, NumPy, Pillow, scipy, contourpy and shapely.
All geometry, noise, palettes and layout are original to the Fjord trial.
"""
from pathlib import Path
import numpy as np, scipy.ndimage as nd, scipy.spatial as spatial, contourpy, shapely
from shapely.geometry import Polygon
from PIL import Image
import json, struct, time, sys
ROOT=Path(__file__).resolve().parents[3]
A=Path(__file__).resolve().parent
ASSETS=ROOT/'app/src/main/assets/fjord'
ART=ROOT/'app/fjord/art'
OUT=A/'build'
for p in (ASSETS,ART,OUT):p.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(928)
W,H=1200,720
PX,PY=300,144
XB,YB=W+PX*2,H+PY*2
zz,xx=np.mgrid[-PY:H+PY,-PX:W+PX].astype('f')
def sat(x):return np.clip(x,0,1)
def smooth(v):
 v=sat(v)
 return v*v*(3-2*v)
def mix(a,b,u):return a+(b-a)*u
def vec(v):return np.array(v,dtype='f')
def noise(size,aspect=1.,shape=None):
 h,w=xx.shape if shape is None else shape
 m=int(np.ceil(h/size))+3;n=int(np.ceil(w/size/aspect))+3
 return nd.zoom(rng.standard_normal((m,n),dtype='f'),(h/m,w/n),order=3)
def fbm(size,n=5,fall=.56,aspect=1):
 return sum(noise(size/2**i,aspect)*fall**i for i in range(n))/np.sqrt(sum(fall**(2*i) for i in range(n)))
def sample(field,x,z,ord=1):
 return nd.map_coordinates(field,[z+PY,x+PX],order=ord,mode='nearest')
def save(a,path):
 Image.fromarray(np.clip(np.rint(a),0,255).astype('uint8')).save(path,optimize=True)
# Hand-drawn planar controls. Smoothed, then eroded into individual ice shelves.
fjord=[(39,260),(65,183),(21,120),(56,75),(137,26),(223,23),(296,45),(329,133),(391,152),(432,202),(470,212),(524,198),(604,203),(674,158),(723,97),(828,83),(907,33),(1034,36),(1084,72),(1053,122),(1130,152),(1170,186),(1160,262),(1086,294),(1086,325),(1165,366),(1167,471),(1139,527),(1111,620),(1002,675),(926,626),(907,556),(869,559),(854,628),(793,676),(716,645),(665,638),(598,684),(501,645),(459,595),(396,590),(341,639),(264,653),(210,614),(193,552),(138,539),(90,570),(32,522),(44,463),(98,408),(53,346)]
islands=[
 [(395,365),(461,294),(517,282),(590,283),(664,266),(711,223),(808,177),(836,205),(802,255),(779,311),(750,353),(742,406),(709,464),(655,456),(615,417),(525,413),(486,378),(428,386)],
 [(189,180),(221,144),(289,171),(314,204),(283,217),(219,200)],
 [(196,354),(272,343),(335,366),(312,421),(260,466),(246,429),(240,389)],
 [(267,526),(328,472),(389,460),(383,502),(351,544),(302,565)],
 [(438,553),(491,534),(542,565),(579,617),(505,613)],
 [(886,462),(919,429),(948,431),(938,465),(908,514),(872,503)],
 [(926,114),(965,87),(994,100),(976,148),(923,153)],
 [(1020,524),(1053,481),(1075,488),(1068,518),(1024,557)],
]
def raster(poly):
 # Strict inside via scanline crossing, independent of art tooling.
 t=np.zeros(xx.shape,bool)
 for (x,z),(u,v) in zip(poly,poly[1:]+poly[:1]):
  if z!=v:t^=((zz>z)!=(zz>v)) & (xx < x+(zz-z)*((u-x)/(v-z)))
 return t
sea=raster(fjord)
for sh in islands:sea &= ~raster(sh)
ed=lambda x:(nd.distance_transform_edt(x)-nd.distance_transform_edt(~x)).astype('f')
base=nd.gaussian_filter(ed(sea),7)
# Fractured edges recede around the two ends of the bridge, never underneath it.
safe=np.maximum(abs(xx-540)-92,abs(zz-242)-46)
d=base+(fbm(28,5,.58)*4.6+fbm(8,3)*1.32)*smooth((safe-1)/35)
gate=smooth((135-abs(xx-540))/45)*smooth((150-abs(zz-242))/50)
d=mix(d,40-abs(zz-242),gate)
for x,z,r in [(177,305,58),(357,245,40),(968,337,96),(1040,364,66),(418,245,56),(672,232,53),(478,481,42),(688,546,69)]:
 d=np.maximum(d,r-np.hypot(xx-x,zz-z))
water=d>0
def fill_small(m,threshold):
 label,_=nd.label(m)
 return np.bincount(label.ravel())[label]>threshold
# Remove isolated pockets, tiny sliver obstacles and tears.
parts,num=nd.label(water)
water=parts==parts[PY+305,PX+177]
parts,num=nd.label(~water)
water|=np.bincount(parts.ravel())[parts]<380
water=nd.binary_closing(nd.binary_opening(water,iterations=4),iterations=4)
water=nd.gaussian_filter(water.astype('f'),1.22)>.48
d=ed(water)
wall=(~water[PY:PY+H,PX:PX+W]).copy()
assert wall[:3].all() and wall[-3:].all() and wall[:,:3].all() and wall[:,-3:].all()
assert not wall[210:275,448:633].any()
assert wall[188,448:633].all() and wall[296,448:633].all()
for shut in [False,True]:
 ok=~wall.copy()
 if shut:ok[188:297,448:633]=False
 safe_route=nd.distance_transform_edt(ok)>20
 labels,n=nd.label(safe_route)
 assert labels[305,177]==labels[337,968]!=0
 print('CLOSED' if shut else 'OPEN','open fraction',round(float(ok.mean()),4),'40-cell paths',n)
(ASSETS/'arena.bin').write_bytes(struct.pack('<4sII',b'FJD1',W,H)+np.packbits(wall.ravel(),bitorder='little').tobytes())
# Hand-built colour ramps use sRGB units. coast field stores inshore depth, shadow and warp.
macro=fbm(133,5)
n1=fbm(67,6,.56)
n2=fbm(19,5)
n3=fbm(7,4,.63)
wind=fbm(11,5,.54,3.)
mass=nd.gaussian_filter(np.maximum(-d,0),3.)
crest=smooth(mass/94)
seaedge=smooth((mass+1)/12)
slope=(6.5+4*sat(n1*.5+.48))*seaedge+4
height=slope+smooth(mass/36)*(10+4.9*n1+1.7*n2)+crest*(11+8*macro+4*n2)
height+=np.maximum(0,n1-.88)*smooth(mass/33)*8.5
height+=smooth(mass/40)*3.3*abs(fbm(34))
height=np.maximum(4.5+seaedge*5,height)
# Exposed upper edges get shallower to preserve a legible upper lane.
dh=nd.gaussian_filter(d,6)
lip=sat(np.gradient(dh,axis=0)*-1.)
height=height*(1.-.40*lip*(1.-smooth(mass/46)))
height*=.84+.16*smooth((safe+5)/55)
# Deep rock foundations outside playable region. Broad sculpted ridges flow toward shore.
height=np.minimum(height,72)
height+=np.minimum(np.maximum.reduce([-xx,xx-W,-zz,zz-H,xx*0])*.18,36)
heights=(height+.8*n3).astype('f')
t=time.time()
def fissures(spacing,jitter,thin):
 # Domain-warped ridges of equidistance to irregular glacial blocks.
 pts=rng.uniform([0,0],[XB,YB],(int(XB*YB/spacing**2),2))
 k=spatial.cKDTree(pts)
 u=xx+PX+n1*jitter+n3*(jitter*.115)
 v=zz+PY+n2*jitter*.6+wind*(jitter*.1)
 a,_=k.query(np.column_stack([u.ravel(),v.ravel()]),k=2,workers=3)
 gap=(a[:,1]-a[:,0]).reshape(xx.shape).astype('f')
 return np.exp(-gap/thin),np.exp(-gap/(thin*5))
f1,stain1=fissures(89,7,1.38)
f2,stain2=fissures(36,2.5,.85)
f3,stain3=fissures(16,1.25,.74)
v=fbm(41,5)
faults=np.clip(f1*sat(.65+v*.58)+f2*sat(n2*.51-.04)+f3*sat(n3*.42-.26),0,1)
shelf=(1-smooth((mass-4)/38))
inland=sat(.53+.21*n1+.17*macro+.12*n2+.055*n3+.05*wind-.34*stain1-.12*stain2-.9*faults)
# Restrained moonlit blue, glassy veins and wind-blown snow caps.
ice=vec([36,107,146])+(vec([198,228,235])-vec([36,107,146]))*inland[...,None]
ice+=vec([36,31,21])*shelf[...,None]
ice+=vec([16,17,18])*np.maximum(0,n3-.75)[...,None]
ice+=vec([7,11,12])*rng.normal(size=xx.shape).astype('f')[...,None]
ice+=vec([59,59,53])*np.maximum(0,np.roll(faults,1,axis=0)-faults)[...,None]
ice+=vec([32,29,21])*np.exp(-np.maximum(mass-1,0)/3)[...,None]
ice=np.clip(ice,8,231)
save(ice,ART/'shelf.png')
gy,gx=np.gradient(nd.gaussian_filter(heights,2)+.22*n3-.99*faults)
norm=np.dstack([-.56*gx,.56*gy,np.ones_like(gx)])
norm/=np.linalg.norm(norm,axis=2,keepdims=True)
save(127.5*(1+norm),ART/'facets.png')
# Ray-height occlusion of channels. Sun comes from upper left, high above horizon.
top=np.where(water,-1.,heights)
shade=np.zeros_like(d)
for i in range(2,66,2):
 s=np.roll(top,(round(i*.57),round(i*.82)),axis=(0,1))
 shade=np.maximum(shade,s-i*1.29)
occl=nd.gaussian_filter(sat(shade/6.),2.4)
shelf_s=1-smooth((d+4+n1*4.+n3*.85)/59.)
coast=sat(.55*shelf_s+.4*np.exp(-np.maximum(d,0)/9)+.035*n2+.025*n3)
surf=sat(.40+.062*macro+.043*n1+.031*wind+.018*n3+.026*n2)
depth=np.dstack([surf,coast,occl, np.clip((d+10)/70,0,1)])
save(depth*255,ART/'soundings.png')
watercol=vec([8,27,48])+surf[...,None]*vec([14,40,46])+coast[...,None]*vec([8,43,42])
watercol*=1.-occl[...,None]*.33
# Slightly warmer sun sparkles and broken shore foam.
watercol+=np.exp(-np.square((d-2.-n2*.7)/.93))[...,None]*vec([29,52,48])*sat(n3+.46)[...,None]
save(watercol,ART/'sea_color.png')
# Tileable and band-limited grain used by material shaders, four independent channels.
def wave_tile(sz=512):
 a=rng.standard_normal((sz,sz)).astype('f')
 def channel(s):
  b=nd.gaussian_filter(a,s,mode='wrap')
  return (b-b.mean())/max(.0001,b.std())
 surf=(channel(11)*.7+channel(5)*.47+channel(2.5)*.30+channel(1.15)*.2)
 sx=np.roll(surf,1,axis=1)-np.roll(surf,-1,axis=1)
 szd=np.roll(surf,1,axis=0)-np.roll(surf,-1,axis=0)
 return np.dstack([.5+.42*sx,.5+.42*szd,.5+.17*surf,.5+.18*channel(.72)])
save(wave_tile()*255,ART/'wave.png')
# Mesh: ice cap, fractured side layers. Hole edges are shared exactly, no floating strips.
shape=nd.gaussian_filter((-d).astype('f'),.87)
shape[0,:]=shape[-1,:]=shape[:,0]=shape[:,-1]=-10
contour=contourpy.contour_generator(x=xx[0,:],y=zz[:,0],z=shape,line_type='Separate')
ls=contour.lines(0)
polys=sorted([shapely.simplify(Polygon(x),.74,preserve_topology=True) for x in ls if len(x)>7],key=lambda p:-p.area)
assert len(polys)>=6
shelves=[Polygon(polys[0].exterior.coords,[polys[1].exterior.coords])]+polys[2:]
vertices=[];faces=[];walls=[];wfaces=[];wcolors=[]
def border(ring):
 pts=np.array(ring.coords)[:-1,:]
 delta=np.roll(pts,-1,axis=0)-pts
 count=np.ceil(np.linalg.norm(delta,axis=1)/6.).astype(int)
 out=np.concatenate([p+(np.arange(max(1,n))/max(1,n))[:,None]*v for p,v,n in zip(pts,delta,count)])
 return out
for i,p in enumerate(shelves):
 edges=[border(r) for r in [p.exterior]+list(p.interiors)]
 # Variable-rate triangulation uses larger cells away from the action.
 x0,z0,x1,z1=p.bounds
 grid=np.mgrid[x0:x1:6.9,z0:z1:6.9].reshape(2,-1).T
 grid+=rng.uniform(-2.6,2.6,grid.shape)
 grid=grid[shapely.contains_xy(p.buffer(-2.65),grid[:,0],grid[:,1])]
 xy=np.concatenate(edges+[grid])
 elev=sample(heights,xy[:,0],xy[:,1])
 simplices=spatial.Delaunay(xy).simplices
 t0,t1,t2=xy[simplices].transpose(1,0,2)
 u=t1-t0;v=t2-t0
 simplices=simplices[np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])>1e-7]
 m=xy[simplices].mean(axis=1)
 simplices=simplices[shapely.contains_xy(p,m[:,0],m[:,1])]
 # Verify boundary edges and fill extremely narrow cusps with exact constrained triangles.
 import collections
 seen=collections.Counter(tuple(sorted([a,b])) for tri in simplices for a,b in zip(tri,[tri[1],tri[2],tri[0]]))
 start=0
 for points in edges:
  count=len(points)
  for j in range(count):
   pair=tuple(sorted([start+j,start+(j+1)%count]))
   if seen[pair]!=1: print('boundary warning',i,pair,seen[pair])
  start+=count
 faces.extend((simplices[:,::-1]+len(vertices)).tolist())
 vertices.extend(np.column_stack([xy[:,0],-xy[:,1],elev]).tolist())
 for edge in edges:
  n=len(edge);start=len(walls)
  tangent=np.roll(edge,-1,axis=0)-np.roll(edge,1,axis=0)
  tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1.e-6)
  normal=np.column_stack([-tangent[:,1],tangent[:,0]])
  if sample(d,*(edge+normal*1.5).T).sum()<0:normal*=-1
  rim=sample(heights,*edge.T)
  # Striated clear-blue ice under a crown of fine granular snow.
  a=sample(n3,*edge.T);v=sample(n2,*edge.T)
  rib=(.8+.27*a+.09*v)*rng.uniform(.8,1.22,n)
  amp=np.clip(.90+.10*a+.08*v+.08*sample(n1,*edge.T),.58,1.22)
  sections=[(0,0.,[168,212,226]),(.10,1.25,[147,202,220]),(.15,1.50,[87,167,203]),(.31,.92,[48,124,164]),(.62,1.6,[33,96,143]),(.79,1.9,[39,128,171]),(.94,2.4,[25,91,126]),(1.,2.9,[23,82,105]),(1.45,3.5,[9,43,73])]
  for k,(pct,spread,col) in enumerate(sections):
   at=edge+normal*(spread*rib)[:,None]
   level=rim*(1.-pct)+np.sin(pct*np.pi)*v*.51
   walls.extend(np.column_stack([at[:,0],-at[:,1],level]).tolist())
   wcolors.extend((amp[:,None]*np.array(col)).tolist())
   if k:
    for j in range(n):
     a0=start+(k-1)*n+j;b0=start+(k-1)*n+(j+1)%n
     wfaces.append((a0,b0,b0+n,a0+n))
np.savez_compressed(OUT/'terrain.npz',verts=np.array(vertices,dtype='f'),faces=np.array(faces,dtype='i'),cliff=np.array(walls,dtype='f'),wallfaces=np.array(wfaces,dtype='i'),wallcolor=np.clip(wcolors,0,255).astype('uint8'),height=heights.astype('f'),distance=d.astype('f'))
print('ice peaks',len(vertices),'cliff',len(walls),'faces',len(faces),len(wfaces),'in',round(time.time()-t,2),'s')
