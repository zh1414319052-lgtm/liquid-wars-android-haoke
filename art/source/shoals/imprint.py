# SPDX-License-Identifier: GPL-3.0-or-later
"""Mill a chassis along the playable contour. Each bore, inlet and landing
has the same metric centre in Blender, in GLB and in the simulation."""
from roster import *
from PIL import Image
import shapely as sh
import numpy as np
import contourpy
from scipy import ndimage as nd
def contours(r):
 tag=r['tag']
 folder=OUTPUT/tag
 image=np.asarray(Image.open(folder/'pass.png'))>127
 signed=nd.distance_transform_edt(image)-nd.distance_transform_edt(~image)
 field=nd.gaussian_filter(signed,.72)
 rings=contourpy.contour_generator(z=field,line_type='Separate').lines(0)
 rings=sorted((sh.Polygon(x).simplify(.71,preserve_topology=True) for x in rings if len(x)>4),key=lambda p:-p.area)
 shell=sh.box(-340,-160,1540,880)
 assert len(rings) and sh.is_valid(rings[0])
 water=sh.Polygon(rings[0].exterior.coords,[q.exterior.coords for q in rings[1:]])
 assert water.is_valid
 structure=shell.difference(water)
 points=[];polys=[];heights=[];colours=[]
 def shell_mesh(level,width,shader):
  body=structure.buffer(-width,quad_segs=2,join_style='bevel').simplify(.67,preserve_topology=True)
  verts=[];faces=[];heights0=[]
  for poly in sh.get_parts(body):
   if poly.area<6:continue
   positions=sh.get_coordinates(sh.constrained_delaunay_triangles(poly)).reshape((-1,4,2))[:,:3]
   v,tri=np.unique(positions.reshape(-1,2),axis=0,return_inverse=True)
   tri=tri.reshape(-1,3)
   stack=len(verts)
   verts.extend(v);heights0.extend([level]*len(v))
   a,b,c=[v[tri[:,k]]for k in (0,1,2)]
   positive=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])>0
   tri[positive]=tri[positive,::-1]
   faces.extend(tri+stack)
   for ring in [poly.exterior,*poly.interiors]:
    xz=sh.get_coordinates(ring)[:-1]
    if len(xz)<3:continue
    n=len(xz);start=len(verts)
    verts.extend(xz);verts.extend(xz)
    heights0.extend([level]*n+[max(-.4,level-8.)]*n)
    for j in range(n):
     i0=start+j;i1=start+(j+1)%n
     faces.append([i0,i0+n,i1+n]);faces.append([i1+n,i1,i0])
  polys.extend(np.array(faces)+len(points))
  points.extend(verts);heights.extend(heights0);colours.extend([shader]*len(faces))
 for z,d,c in [(1.7,.0,0),(2.06,.67,6),(3.4,1.45,1),(4.12,2.1,2),(5.92,3.6,0),(7.04,4.34,3),(7.88,6.2,4),(8.26,7.44,5),(8.55,8.31,3)]:
  shell_mesh(z,d,c)
 xyz=np.asarray(points)
 vertices=np.c_[xyz[:,0],-xyz[:,1],np.asarray(heights)]
 # Cheaper LOD for the runtime. The same physical footprint retains the
 # layered shoulder and real side faces. Fine mill marks use a light map.
 assert np.max(polys)<len(vertices)
 np.savez(folder/'frame.npz',vert=vertices.astype('f'),tris=np.array(polys,dtype='i'),mat=np.array(colours,dtype='i'),room=-signed.astype('f'))
 print(tag,'frame',len(polys),'triangles',len(rings)-1,'cutouts')
if __name__=='__main__':
 for r in selected():contours(r)
