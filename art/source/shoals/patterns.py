# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract reusable geometry and shader slots from the approved master 03."""
import bpy,os,sys,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector
folder=Path(__file__).resolve().parent
output=folder/'study'
source=output/'03_霓虹电阵.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
sc=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
materials=sorted(list(bpy.data.materials),key=lambda m:m.name)
info=[]
for m in materials:
 node=m.node_tree.nodes.get('Principled BSDF')
 entry=dict(name=m.name)
 for label in ('Base Color','Roughness','Metallic','Coat Weight','Coat Roughness','Emission Color','Emission Strength'):
  v=node.inputs[label].default_value
  entry[label]=float(v) if isinstance(v,float) else list(v)
 info.append(entry)
print('Source materials',[m.name for m in materials])
cache={};blocks={}
def shapes(ob):
 key=ob.data if not ob.modifiers else ob
 if key not in cache:
  ref=ob.evaluated_get(dg)
  me=ref.to_mesh()
  coords=np.empty(len(me.vertices)*3,np.float32)
  me.vertices.foreach_get('co',coords)
  idx=np.empty(3*len(me.loop_triangles),np.int32)
  me.loop_triangles.foreach_get('vertices',idx)
  slot=materials.index(bpy.data.materials[me.materials[0].name])
  cache[key]=coords.reshape(-1,3),idx.reshape(-1,3),slot
  ref.to_mesh_clear()
 p,f,m=cache[key]
 mt=np.asarray(ob.matrix_world)
 return p@mt[:3,:3].T+mt[:3,3],f,m
def insert(name,p,f,i,center):
 q=blocks.setdefault(name,([],[],[]))
 q[1].extend(f+len(q[0]))
 q[0].extend(p-np.array(center))
 q[2].extend([i]*len(f))
for b in sc.collection.children:
 name=b.name[:2]
 if name not in ['01','02','05']:continue
 for obj in b.objects:
  if obj.type not in ['CURVE','MESH']:continue
  p,f,m=shapes(obj)
  x,y,z=(np.max(p,axis=0)+np.min(p,axis=0))*.5
  if name=='05':
   if x<0:insert('power',p,f,m,(-7.6,3.334,.0))
  if name=='01':
   if obj.name.startswith('Orbit')or obj.name.startswith('Block') and abs(math.hypot(x,y)-2.916)<.025 and abs(z-.016)<.003:insert('dial',p,f,m,(0.,0.,0.))
   if abs(x)<1.611 and abs(y)<.975 and (obj.name.startswith(('Disc','Machined','Board'))):
    insert('deck',p,f,m,(0.,0.,0.))
  if name=='02':
   if y>4.86 and abs(x)<11.99:
    j=round((x-.64)/3.747)
    if 0<=j<=2:
     x0=j*3.747+.64;y0=6.434+(.27 if j%2 else -.13)
     if abs(x-x0)<1.88 and abs(y-y0)<1.48 and np.ptp(p[:,0])<5:
      insert(('fan','grate','chevron')[j],p,f,m,(x0,y0,0.))
   elif x<-10.13 and .54<y<4.89:
    insert('inductor',p,f,m,(-11.91,2.24,0.))
s={}
for name,(v,f,m) in blocks.items():
 s[name+'_p']=np.asarray(v,dtype='f')
 s[name+'_f']=np.asarray(f,dtype='i')
 s[name+'_m']=np.asarray(m,dtype='i')
 print(name,len(f),'triangles',np.round(np.min(v,axis=0),2),np.round(np.max(v,axis=0),2))
np.savez_compressed(output/'forms.npz',**s)
(output/'forms.json').write_text(json.dumps(info,ensure_ascii=False,indent=1))
