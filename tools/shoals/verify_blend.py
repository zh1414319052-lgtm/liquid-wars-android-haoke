# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only audit of the editable Blender source of the wide charts. Use
Blender 5.2, in background, with --factory-startup --disable-autoexec
--python-exit-code 1 --python tools/shoals/verify_blend.py -- report.json [ids].
Nothing is saved or rendered. Split the ids to run several at once."""
import bpy,hashlib,json,math,sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2];here=root/'art/source/shoals';sys.path.insert(0,str(here))
from realm_constants import SE,MARGIN
def need(ok,label):
    if not ok:raise ValueError(label)
args=sys.argv[sys.argv.index('--')+1:];ids=[int(a) for a in args[1:]] or list(range(1,51))
game=json.loads((root/'app/fjord/shoals/roster.gd').read_text().split('const ARENAS:=')[1].splitlines()[0]);data=[]
for n in ids:
    p=here/'scenes'/f'{n:02d}_wide.blend';bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False);sc=bpy.context.scene;W,H=game[n]['size']
    mesh=[o for o in sc.objects if o.type=='MESH'];cam=sc.camera
    need(not [i for i in bpy.data.images if i.source=='FILE' and i.filepath and not i.packed_file] and not bpy.data.libraries,(n,'outside files'))
    need(len(mesh)>=2 and all(math.isfinite(v) for o in mesh for row in o.matrix_world for v in row),(n,'meshes'))
    axis=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
    need(cam.data.type=='ORTHO' and abs(-axis.z-SE)<1e-4 and abs(axis.x)<1e-5,(n,'camera',axis[:]))
    need(abs(cam.data.ortho_scale-max(W+2*MARGIN,H*SE+2*MARGIN))<.01,(n,'field of view'))
    need(abs(sc.render.resolution_x/sc.render.resolution_y-(W+2*MARGIN)/(H*SE+2*MARGIN))<.01 and max(sc.render.resolution_x,sc.render.resolution_y)>3000,(n,'picture size'))
    top=max((o.matrix_world@Vector(c)).z for o in mesh for c in o.bound_box);need(top>36,(n,'no raised ground'))
    data.append(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),meshes=len(mesh),triangles=sum(len(o.data.loop_triangles) or sum(len(f.vertices)-2 for f in o.data.polygons) for o in mesh),materials=len(bpy.data.materials),resolution=[sc.render.resolution_x,sc.render.resolution_y]))
    print('VERIFIED',p.name,len(mesh),data[-1]['triangles'],data[-1]['resolution'],flush=True)
need(len({d['sha256'] for d in data})==len(ids),'repeated scene')
Path(args[0]).write_text(json.dumps(dict(blender=bpy.app.version_string,scenes=data),indent=1)+'\n')
