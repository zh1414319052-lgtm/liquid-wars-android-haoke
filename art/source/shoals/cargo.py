# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender CLI -- 20 21 22 7 --study, or no item numbers for the complete set.
The icons, editable workshop, rotatable gallery and live drops share the same geometry."""
from pathlib import Path
import sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roster import GFX,SCENES,OUTPUT
from powers import *
from forge import export
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def make(i,lod=1.):
 b=Bench(lod)
 if i in (20,21,22,7):power(b,i)
 else:
  from curios import curio
  curio(b,i)
 return b
def studio(scene):
 world=scene.world=bpy.data.worlds.new('Midnight silk')
 if world.node_tree is None:world.use_nodes=True
 tree=world.node_tree;sky=tree.nodes['Background']
 sky.inputs['Color'].default_value=(.43,.52,.68,1);sky.inputs['Strength'].default_value=.48
 # A broad horizon strip for polished edges, no external HDRI.
 tc=tree.nodes.new('ShaderNodeTexCoord');tc.location=(-1040,0)
 n=tree.nodes.new('ShaderNodeSeparateXYZ');n.location=(-780,0)
 tree.links.new(tc.outputs['Generated'],n.inputs[0])
 ac=tree.nodes.new('ShaderNodeMath');ac.operation='MULTIPLY_ADD'
 ac.inputs[1].default_value=.5;ac.inputs[2].default_value=.5;ac.location=(-604,0)
 tree.links.new(n.outputs[2],ac.inputs[0])
 grad=tree.nodes.new('ShaderNodeValToRGB');grad.location=(-369,0)
 tree.links.new(ac.outputs[0],grad.inputs[0])
 ramp=grad.color_ramp
 ramp.elements[0].color=(.411,.523,.684,1)
 ramp.elements[1].color=(.131,.141,.227,1)
 for pos,c in [(.19,(.44,.51,.79,1)),(.33,(.07,.13,.34,1)),(.392,(.039,.051,.09,1)),
              (.411,(2.11,1.71,1.69,1)),(.47,(2.03,1.89,1.5,1)),(.504,(.27,.28,.3,1)),
              (.562,(.062,.08,.14,1)),(.68,(.61,.86,1.11,1)),(.72,(.29,.38,.69,1))]:
  ramp.elements.new(pos).color=c
 tree.links.new(grad.outputs[0],sky.inputs['Color'])
 lights=[]
 def area(name,pos,xyz,energy,w,h):
  data=bpy.data.lights.new(name,'AREA');data.color=xyz;data.energy=energy;data.shape='RECTANGLE';data.size=w;data.size_y=h
  lamp=bpy.data.objects.new(name,data)
  scene.collection.objects.link(lamp)
  lamp.rotation_euler=(-V(pos)).to_track_quat('-Z','Y').to_euler()
  lamp.location=pos;lights.append((lamp,V(pos)))
 area('01   Warm silk',(-23,28,36),(1.,.917,.833),2238,30,20)
 area('02   Sapphire rim',(28,16,-5),(.51,.82,1.),3270,19,28)
 area('03   Bronze foil',(29,-19,17),(1.,.703,.46),1160,16,15)
 area('04   Frost edge',(-27,-8,5),(.75,.89,1.),1190,8,25)
 area('05   Top strip',(-3,37,8),(1.,.88,.69),2205,33,9)
 area('06   Catchlight',(12,36,47),(1.,1.,1.),1376,8,6)
 area('07   Left strip',(-42,16,37),(1.,1.,.959),2071,4,19)
 area('08   Top bounce',(0,9.31,39),(1.,.986,.934),406,5,3)
 area('09   Edge',(7,-26,33),(.62,.81,1.),680,6,13)
 return lights
def photo(i,ob,cam,lights,scene,pitch,yaw,roll,out):
 direction=V((sin(radians(yaw))*cos(radians(pitch)),-cos(radians(yaw))*cos(radians(pitch)),sin(radians(pitch))))
 rot=(-direction).to_track_quat('-Z','Y')@Quaternion(Z,radians(roll))
 basis=np.array([tuple(rot.inverted()@(ob.matrix_world@v.co)) for v in ob.data.vertices])
 low=V(basis.min(axis=0));high=V(basis.max(axis=0));mid=rot@((low+high)*.5)
 cam.rotation_euler=rot.to_euler();cam.location=mid+direction*153
 cam.data.ortho_scale=max((high-low)[0],(high-low)[1])*1.107
 framing=[round(v,5)for v in (mid.x,mid.z,-mid.y,cam.data.ortho_scale)]
 for lamp,p in lights:
  lamp.location=mid+rot@p
  lamp.rotation_euler=(mid-lamp.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(out)
 bpy.ops.render.render(write_still=True)
 return framing
def build():
 started=time.time()
 selection=[int(a)for a in args if a.isdecimal()]
 all_items=selection or list(range(23));trial=bool(selection) or '--study' in args
 size=int(next((a.split('=')[1]for a in args if a.startswith('--size=')),384))
 samples=int(next((a.split('=')[1]for a in args if a.startswith('--samples=')),24))
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 scene.name='Liquid Wars • Cabinet of curiosities'
 icons=GFX/'icons' if not trial else OUTPUT/'study'
 icons.mkdir(exist_ok=True)
 cabinet=bpy.data.collections.new('23   Portable powers');scene.collection.children.link(cabinet)
 mats=materials();parts=[]
 data={}
 for i in all_items:
  b=make(i)
  o=b.object(cabinet,f'Drop{i:02d}',mats,((i%6-2.5)*38,(1.5-i//6)*38,0.),ambient=not trial)
  data[i]={'verts':len(b.pos),'tris':sum(len(p)-2 for p in b.faces)}
  print('Form',i,data[i],flush=True)
  parts.append(o)
 lights=studio(scene)
 lens=bpy.data.cameras.new('Cabinet')
 camera=bpy.data.objects.new('Cabinet',lens);scene.collection.objects.link(camera)
 lens.type='ORTHO';lens.ortho_scale=241;lens.clip_end=550
 camera.location=(0,-55,266);camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
 scene.camera=camera
 scene.render.engine='CYCLES'
 scene.cycles.samples=samples;scene.cycles.use_denoising=True;scene.cycles.max_bounces=4
 scene.cycles.transparent_max_bounces=4;scene.cycles.sample_clamp_indirect=3.
 scene.render.resolution_x=2920;scene.render.resolution_y=1856;scene.render.resolution_percentage=100
 scene.render.film_transparent=True
 scene.view_settings.view_transform='Standard';scene.view_settings.exposure=.0
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
 scene.render.image_settings.color_depth='8'
 bpy.context.preferences.filepaths.save_version=0
 scene.render.filepath='//collection.png'
 bpy.context.view_layer.update()
 if not trial:
  for screen in bpy.data.screens:
   for area in screen.areas:
    if area.type=='VIEW_3D':
     sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=1200;sp.clip_start=.05;sp.overlay.show_overlays=False
     sp.shading.color_type='VERTEX';sp.shading.light='STUDIO'
  for light,p in lights:
   light.location=p*7;light.data.energy*=49;light.data.size*=7;light.data.size_y*=7
  bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/'经典道具_23.blend'),compress=True)
  for light,p in lights:
   light.location=p;light.data.energy/=49;light.data.size/=7;light.data.size_y/=7
  for o in parts:
   o.location=(0,0,0)
  bpy.context.view_layer.update()
  export(GFX/'cargo.glb')
 if '--export' in args:return
 scene.render.resolution_x=size;scene.render.resolution_y=size
 for i,o in zip(all_items,parts):
  for obj in parts:obj.hide_render=obj!=o
  pitch={0:71,2:72,3:74,4:71,5:73,6:70,7:79,8:77,12:74,13:75,14:74,16:76,18:73,20:74,21:78,22:88}.get(i,75)
  yaw={0:-9,3:-3,4:-6,5:6,6:6,7:3,8:5,12:7,13:-8,14:11,18:7,20:-9,21:5,22:-4}.get(i,5)
  roll={0:8,1:-2,3:2,4:-7,5:3,6:2,7:1,8:7,12:-4,13:5,14:10,16:3,17:-1,18:1,20:8,21:-5,22:4}.get(i,-yaw)
  data[i]['view']=[pitch,yaw,roll]
  data[i]['focus']=photo(i,o,camera,lights,scene,pitch,yaw,roll,icons/f'{i:02d}.png')
  print('Portrait',i,'ready after',round(time.time()-started,1),'s',flush=True)
  if '--back' in args:photo(i,o,camera,lights,scene,19,30,0,icons/f'{i:02d}-edge.png')
 (OUTPUT/('study.json'if trial else 'cabinet.json')).write_text(json.dumps(data,indent=1))
 if not trial:
  views=[q['view']+q['focus'] for q in data.values()]
  (GFX/'poses.gd').write_text('# SPDX-License-Identifier: GPL-3.0-or-later\n# Camera angles, pivot and scale from Blender.\nextends RefCounted\nconst BOOK:='+json.dumps(views)+'\n')
if __name__=='__main__':build()
