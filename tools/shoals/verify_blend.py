# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only audit of each editable Blender source. Use Blender 5.2 in
background with --factory-startup --disable-autoexec --python-exit-code 1
--python tools/shoals/verify_blend.py -- report.json. No re-save or render.
"""
import sys,hashlib,json,math
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
scenes=root/'art/source/shoals/scenes'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,label):
 if not ok: raise ValueError(label)
def scan(p):
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
 sc=bpy.context.scene
 cams=[o for o in sc.objects if o.type=='CAMERA']
 meshes=[o for o in sc.objects if o.type=='MESH']
 ext=[im.name for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file]
 check(not ext and len(bpy.data.libraries)==0 and len(meshes)>0,(p.name,ext,len(meshes)))
 check(all(math.isfinite(x) for o in meshes for row in o.matrix_world for x in row),p.name)
 data=dict(file=p.name,hash=digest(p),meshes=len(meshes),materials=len(bpy.data.materials),external_images=ext,libraries=len(bpy.data.libraries),resolution=[sc.render.resolution_x,sc.render.resolution_y],render_pct=sc.render.resolution_percentage)
 if p.name[:2].isdigit():
  meta=json.loads((scenes/(p.name[:2]+'.json')).read_text())
  check(sc.camera is not None and sc.camera.name=='Survey · 90°',p.name)
  check(len(cams)==4 and sc.render.engine=='CYCLES',p.name)
  check(data['resolution']==[1600,720] and data['render_pct']==100,(p.name,'output'))
  check(abs(sc.camera.data.ortho_scale-764.*20/9)<.001,(p.name,'field of view'))
  data['cameras']={}
  for o in cams:
   axis=o.matrix_world.to_quaternion()@Vector((0.,0.,-1.))
   check(o.data.type=='ORTHO' and (axis-Vector((0.,0.,-1.))).length<1e-6 and abs(o.rotation_euler.z)<1e-6,(p.name,o.name,axis[:]))
   data['cameras'][o.name]=dict(axis=list(axis),width=o.data.ortho_scale,location=list(o.location))
  keys=meta['meshes']
  check(len(set(keys))==len(keys) and all(k in sc.objects for k in keys),(p.name,'mesh names'))
  data['export_objects']=len(keys)
  data['triangles']=sum(len(o.data.loops)-len(o.data.polygons)*2 for o in (sc.objects[k]for k in keys))
  check(data['triangles']==meta['triangles'],(p.name,data['triangles'],meta['triangles']))
  check(all(k in keys for k in meta['pivots']),(p.name,meta['pivots']))
 return data
out=Path(sys.argv[sys.argv.index('--')+1])
data=[]
for path in sorted(scenes.glob('*.blend')):
 rec=scan(path);data.append(rec)
 print('VERIFIED',path.name,rec['meshes'],rec['resolution'],rec['render_pct'],flush=True)
check(len(data)==53 and len({d['hash'] for d in data})==53,'Expected 50 maps and 3 prop files')
out.write_text(json.dumps(dict(blender=bpy.app.version_string,scenes=data),indent=1,ensure_ascii=False)+'\n')
