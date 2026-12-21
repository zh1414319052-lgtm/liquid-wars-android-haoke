# SPDX-License-Identifier: GPL-3.0-or-later
"""A single shelf camera renders all 23 independent, editable solids."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cargo import *
SW,SH=320,144
def center(i):return (i%6-(2 if i>=18 else 2.5))*47.,(1.5-i//6)*34.
def prepare():
 bpy.ops.wm.open_mainfile(filepath=str(SCENES/'经典道具_23.blend'))
 scene=bpy.context.scene
 scene.name='23  •  The cabinet'
 data=json.loads((OUTPUT/'cabinet.json').read_text())
 for i in range(23):
  item=bpy.data.objects[f'Drop{i:02d}']
  setup=data[str(i)]
  x,y=center(i)
  pitch,yaw,roll=map(radians,setup['view'])
  dx,dz,ny,w=setup['focus']
  v=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
  rot=((-v).to_track_quat('-Z','Y')@Quaternion(Z,roll)).inverted()
  item.rotation_mode='QUATERNION'
  item.rotation_quaternion=rot
  item.scale=V((1,1,1))*(33.8/w)
  item.location=V((x,y,0.))-rot@V((dx,-ny,dz))*(33.8/w)
 for lamp in (o for o in scene.objects if o.type=='LIGHT'):
  lamp.location*=2.;lamp.data.energy*=4.;lamp.data.size*=2.;lamp.data.size_y*=2.
 cam=scene.camera
 cam.rotation_euler=(0.,0.,0.);cam.location=(0,0,212);cam.data.ortho_scale=SW
 mesh=bpy.data.meshes.new("Velvet")
 mesh.from_pydata([(-160,-72,0),(160,-72,0),(160,72,0),(-160,72,0)],[],[(0,1,2,3)])
 uv=mesh.uv_layers.new(name='Case');uv.data.foreach_set('uv',np.array([0,0,1,0,1,1,0,1],np.float32))
 mat=bpy.data.materials.new('Velvet')
 if mat.node_tree is None:mat.use_nodes=True
 nodes=mat.node_tree.nodes;links=mat.node_tree.links
 n=nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(GFX/'velvet.webp'));n.image.pack();n.location=(-531,319)
 em=nodes.new("ShaderNodeEmission");em.location=(-109,362)
 links.new(n.outputs[0],em.inputs[0]);links.new(em.outputs[0],nodes['Material Output'].inputs['Surface'])
 mesh.materials.append(mat)
 bed=bpy.data.objects.new('Backdrop',mesh);scene.collection.objects.link(bed)
 bed.location=(0,0,-23.);bed.visible_glossy=False;bed.visible_shadow=False;bed.visible_diffuse=False
 scene.cycles.samples=32
 scene.render.resolution_x=3200;scene.render.resolution_y=1440
 scene.render.film_transparent=False
 scene.render.filepath='//cabinet.png'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/'道具全览_23.blend'),compress=True)
 folder=OUTPUT/'cabinet';folder.mkdir(exist_ok=True)
 scene.render.filepath=str(folder/'reference-full.png')
 bpy.ops.render.render(write_still=True)
if __name__=='__main__':prepare()
