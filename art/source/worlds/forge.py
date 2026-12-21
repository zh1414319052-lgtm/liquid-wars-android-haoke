# SPDX-License-Identifier: GPL-3.0-or-later
"""Create one independently editable, packed Blender source & GLB per location.
Blender -b --factory-startup --python-exit-code 1 --python forge.py -- 01 03-59 --render
"""
import bpy,sys,json,os,math,time,hashlib,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from catalogue import *
from mechanisms import *
from frontier import front
from landings import dress
PX,PY=300,144
def material(name,rough,vertex=True,tex=None,metal=0.):
 m=bpy.data.materials.new(name)
 if m.node_tree is None:m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links
 bs=nodes.get('Principled BSDF')
 bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if tex:
  n=nodes.new('ShaderNodeTexImage');n.location=(-510,193)
  n.image=tex
  links.new(n.outputs[0],bs.inputs['Base Color'])
 if vertex:
  n=nodes.new('ShaderNodeVertexColor');n.layer_name='Tint';n.location=(-498,138)
  links.new(n.outputs[0],bs.inputs['Base Color'])
 return m
def geometry(collection,name,verts,faces,mat,uv=False,colors=None,smooth=False,at=(0,0,0),angle=0.):
 me=bpy.data.meshes.new(name)
 if isinstance(verts,np.ndarray):verts=verts.tolist()
 if isinstance(faces,np.ndarray):faces=faces.tolist()
 me.from_pydata(verts,[],faces)
 me.update()
 if uv:
  layer=me.uv_layers.new(name='Survey')
  ids=np.empty(len(me.loops),np.int32)
  me.loops.foreach_get('vertex_index',ids)
  a=np.array(verts,dtype='f')[ids,:2]
  a[:,0]=(a[:,0]+PX)/1800
  a[:,1]=(a[:,1]+864)/1008
  layer.data.foreach_set('uv',a.astype('f').ravel())
 if colors is not None:
  assert len(colors)==len(verts)
  ca=me.color_attributes.new('Tint','FLOAT_COLOR','POINT')
  rgb=np.clip(np.array(colors,dtype='f')/255.,0,1)
  data=np.ones((len(verts),4),dtype='f')
  data[:,:3]=np.where(rgb>.04045,((rgb+.055)/1.055)**2.4,rgb/12.92)
  ca.data.foreach_set('color',data.ravel())
  me.color_attributes.active_color=ca
 if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
 me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
 ob.location=at;ob.rotation_euler.z=angle
 return ob
def export(location):
 bpy.ops.object.select_all(action='DESELECT')
 for ob in bpy.context.scene.objects:
  if ob.type=='MESH':ob.select_set(True)
 bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
 bpy.ops.export_scene.gltf(filepath=str(location),export_format='GLB',export_materials='NONE',export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_texcoords=True,export_normals=True,export_animations=False,export_yup=True,use_selection=True)
 bpy.ops.object.select_all(action='DESELECT')
def generate(row,args):
 started=time.time()
 n=row['id'];tag=row['tag'];name=row['name']
 rnd.seed(218917+n*712)
 folder=OUT/tag
 D=np.load(folder/'land.npz')
 FIELD=D['height'];DIST=D['distance']
 def lookup(terrain,x,z):
  return float(terrain[max(0,min(1007,round(z)+PY)),max(0,min(1799,round(x)+PX))])
 def h(x,z):return lookup(FIELD,x,z)
 def dist(x,z):return lookup(DIST,x,z)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 scene.name=f'{tag}  {row["title"]}'
 def put(label):
  layer=bpy.data.collections.new(label);scene.collection.children.link(layer)
  return layer
 geo=put('01  Relief and bed')
 setting=put('02  Ecology and camps')
 focal=put('03  '+row['landmark'])
 action=put('04  Field mechanisms · local pivots')
 light=put('05  Calibration · 20 to 9')
 tex=bpy.data.images.load(str(GAME/f'earth{tag}.webp'))
 earth=material('No. '+tag+' • hand-tuned strata',.76,False,tex)
 bed=material('Channel • contact shadows',.64,False,tex)
 rock=material('Stepped bank',.71)
 detail=material('Exposed facets',.61)
 enamel=material('Carved fittings',.44,metal=.115)
 geometry(geo,'Crown',D['cap'],D['triangles'],earth,uv=True,smooth=True)
 geometry(geo,'Strata',D['bank'],D['side'],rock,colors=D['ramp'])
 geometry(geo,'Bed',[(-300,-864,0),(1500,-864,0),(1500,144,0),(-300,144,0)],[(0,1,2,3)],bed,uv=True)
 pivots={}
 def install(collection,key,b,mat=detail,at=(0.,0.,0.),angle=0):
  if len(b.v)==0:return None
  ob=geometry(collection,key,b.v,b.f,mat,colors=b.c,at=at,angle=angle)
  if collection==action:
   pivots[key]=dict(position=[round(at[0],4),round(at[2],4),round(-at[1],4)],rotation=round(angle,6))
  return ob
 crown,rubble,camp,occupied=scatter(row,h,dist)
 for b,s in [(crown,'Canopy'),(rubble,'Talus'),(camp,'Village')]:
  install(setting,s,b,enamel if b==camp else detail)
 hamlet,strand,dressing=dress(row,h,dist,occupied)
 install(setting,'Outposts',hamlet,detail)
 install(setting,'Shoals',strand,detail)
 for s,b in zip(['Frontier','Littoral','Towers'],front(row,h,dist,DIST,occupied)):
  install(setting,s,b,detail)
 # Independent seed for the primary silhouette, pivot sculptures and loot.
 rnd.seed(40933+n*667)
 x0,z0=row['points'][8];pad=h(x0,z0)
 monument_model,rotor,hub,axis=monument(row)
 scale=1.24 if n in (4,55,56,57) else 1.46
 install(focal,'Monument',B().add(monument_model,scale=scale),enamel,(x0,-z0,pad))
 if axis:
  assert rotor.v
  install(action,'AxleX' if axis==1 else 'AxleZ',B().add(rotor,scale=scale),enamel,(x0+hub[0]*scale,-z0+hub[1]*scale,pad+hub[2]*scale))
 for title,b,key,y in marks(row):
  x,z=row['points'][key];install(action,title,b,enamel,(x,-z,y))
 for i in range(2):
  x,z=row['points'][4+i];angle=-radians(row['degrees'][i])
  for role,b,mat in zip(['Rails','Barrier','Wheel'],lock(row,i),[detail,detail,enamel]):
   install(action,role+str(i),b,mat,(x,-z,0.),angle)
 assert len(pivots)==8+2*int(row['profile']=='gate')+int(axis>0), (tag,list(pivots))
 # The matched Godot view uses a Y-up camera 1350 units away and the same sun.
 world=scene.world=bpy.data.worlds.new('Clear sky')
 if world.node_tree is None:world.use_nodes=True
 sky=world.node_tree.nodes['Background']
 sky.inputs['Color'].default_value=(.54,.73,.97,1);sky.inputs['Strength'].default_value=.62
 data=bpy.data.lights.new('Main sun','SUN');data.energy=2.35
 data.angle=radians(8);data.color=(1,.962,.88)
 sun=bpy.data.objects.new('Main sun',data);light.objects.link(sun)
 sun.location=(-450,510,900);sun.rotation_euler=Vector((.82,-.57,-1.29)).to_track_quat('-Z','Y').to_euler()
 def shot(label,cx,cz,fov,tilt):
  lens=bpy.data.cameras.new(label);cam=bpy.data.objects.new(label,lens);light.objects.link(cam)
  a=radians(tilt)
  cam.location=Vector((cx,-cz,0))+Vector((0,-cos(a),sin(a)))*1350
  cam.rotation_euler=(Vector((cx,-cz,0))-cam.location).to_track_quat('-Z','Y').to_euler()
  lens.type='ORTHO';lens.ortho_scale=fov*20/9;lens.clip_start=1;lens.clip_end=3200
  return cam
 full=shot('01 Full campaign',600,360,648,62)
 detail_camera=shot('02 Landmark and materials',x0,z0,254,47)
 scene.camera=full
 scene.render.engine='CYCLES'
 scene.cycles.device='CPU';scene.cycles.samples=5;scene.cycles.max_bounces=3
 scene.cycles.use_denoising=True
 scene.render.resolution_x=1600;scene.render.resolution_y=720;scene.render.resolution_percentage=100
 scene.render.film_transparent=False
 scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
 output=GAME/f'world{tag}.glb'
 export(output)
 bpy.ops.file.pack_all()
 assert len(tex.packed_files)>0
 scene.render.filepath='//reference.png'
 bpy.context.preferences.filepaths.save_version=0
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=4800;sp.clip_start=1;sp.overlay.show_overlays=False
 bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/(tag+'_'+row['name']+'.blend')),compress=True)
 faces=sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in scene.objects if ob.type=='MESH')
 record=dict(id=n,habitat=dressing,title=row['title'],name=name,landmark=row['landmark'],monument=[x0,pad,z0],axis=axis,pivots=pivots,triangles=faces,
   geometry_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),terrain_sha256=hashlib.sha256((GAME/f'earth{tag}.webp').read_bytes()).hexdigest(),
   collision_sha256=hashlib.sha256((BIN/f'world{tag}.bin').read_bytes()).hexdigest())
 tide=GAME/'tides'/(tag+'.png')
 if tide.exists():record['shoal_sha256']=hashlib.sha256(tide.read_bytes()).hexdigest()
 (SOURCE/(tag+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2))
 if '--render' in args:
  for label,cm in [('full',full),('detail',detail_camera)]:
   scene.camera=cm;scene.render.filepath=str(folder/('reference-'+label+'.png'))
   bpy.ops.render.render(write_still=True)
 D.close()
 print('EXPORTED',tag,name,'faces',faces,round(time.time()-started,1),'s',flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 failed=[]
 for row in chosen(args):
  try:generate(row,args)
  except Exception:
   traceback.print_exc();failed.append(row['tag'])
 if failed:raise RuntimeError('Failed: '+str(failed))
