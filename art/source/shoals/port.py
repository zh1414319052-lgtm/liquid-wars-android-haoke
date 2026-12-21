# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the navigable diorama, landmark and two independent live pickups."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roster import *
import forge
from forge import material,geometry,export,bpy,np,front as border,dress,radians,Vector,hashlib,time,traceback
from keystones import *
PX,PY=300,144
def generate(r,args):
 row=stage(r)
 sites=json.loads((OUTPUT/r['tag']/'sites.json').read_text())['sites'][str(r['sides'])]
 started=time.time()
 n=row['id'];tag=row['tag'];name=row['name']
 rnd.seed(225653+r["key"]*641)
 folder=OUTPUT/tag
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
 focal=put('03  '+r['landmark'])
 action=put('04  Field mechanisms · local pivots')
 light=put('05  Calibration · 20 to 9')
 tex=bpy.data.images.load(str(GFX/f'earth{tag}.webp'))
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
 if r['key']==60:
  # Fan palms in staggered pairs follow the high-water mark.
  for i in range(1800):
   x=R(-85,1285);z=R(-28,755)
   if not -104<dist(x,z)<-25:continue
   if hypot(x-row['points'][8][0],z-row['points'][8][1])<60 or any(hypot(x-u,z-v)<q+8 for u,v,q in occupied):continue
   tree=B();palm(tree,one([col('458d40'),col('669748'),col('779e42'),malachite]),R(17,30))
   occupied.append((x,z,22))
   crown.add(tree,(x,-z,h(x,z)-1),a=R(0,tau))
   if len(crown.v)>50000:break
 for b,s in [(crown,'Canopy'),(rubble,'Talus'),(camp,'Village')]:
  install(setting,s,b,enamel if b==camp else detail)
 hamlet,strand,dressing=dress(row,h,dist,occupied)
 install(setting,'Outposts',hamlet,detail)
 install(setting,'Shoals',strand,detail)
 for s,b in zip(['Frontier','Littoral','Towers'],border(row,h,dist,DIST,occupied)):
  install(setting,s,b,detail)
 # Independent seed for the primary silhouette, pivot sculptures and loot.
 rnd.seed(40933+n*667)
 x0,z0=row['points'][8];pad=h(x0,z0)
 monument_model,rotor,hub,axis=feature(r,row)
 scale=1.09 if r['key'] in (4,55,56,57,60,61,2) else 1.29
 install(focal,'Monument',B().add(monument_model,scale=scale),enamel,(x0,-z0,pad))
 if axis:
  assert rotor.v
  install(action,['','AxleX','AxleY','AxleZ'][axis],B().add(rotor,scale=scale),enamel,(x0+hub[0]*scale,-z0+hub[1]*scale,pad+hub[2]*scale))
 # The award is an instanced game asset. Two sockets take turns supplying it.
 pickup=gear(r,row)
 for j,(east,south) in enumerate(r['points'][5:7]):
  install(action,'Charm'+str(j),pickup,enamel,(east,-south,13.))
 assert len(pivots)==2+int(axis!=0)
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
 full=shot('01 Full campaign',600,360,674,62)
 detail_camera=shot('02 Landmark and materials',x0,z0,254,47)
 scene.camera=full
 scene.render.engine='CYCLES'
 scene.cycles.device='CPU';scene.cycles.samples=5;scene.cycles.max_bounces=3
 scene.cycles.use_denoising=True
 scene.render.resolution_x=1600;scene.render.resolution_y=720;scene.render.resolution_percentage=100
 scene.render.film_transparent=False
 scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
 output=GFX/f'bay{tag}.glb'
 export(output)
 bpy.ops.file.pack_all()
 assert len(tex.packed_files)>0
 scene.render.filepath='//reference.png'
 bpy.context.preferences.filepaths.save_version=0
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=4800;sp.clip_start=1;sp.overlay.show_overlays=False
 bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/(tag+'_'+row['name']+'.blend')),compress=True)
 faces=sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in scene.objects if ob.type=='MESH')
 record=dict(id=r['num'],key=r['key'],habitat=dressing,title=r['title'],name=name,landmark=r['landmark'],monument=[x0,pad,z0],axis=axis,pivots=pivots,triangles=faces,
   geometry_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),terrain_sha256=hashlib.sha256((GFX/f'earth{tag}.webp').read_bytes()).hexdigest(),
   collision_sha256=hashlib.sha256((RULES/f'bay{tag}.bin').read_bytes()).hexdigest())
 tide=GFX/'tides'/(tag+'.png')
 if tide.exists():record['shoal_sha256']=hashlib.sha256(tide.read_bytes()).hexdigest()
 (SCENES/(tag+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2))
 if '--render' in args:
  for label,cm in [('full',full),('detail',detail_camera)]:
   scene.camera=cm;scene.render.filepath=str(folder/('reference-'+label+'.png'))
   bpy.ops.render.render(write_still=True)
 D.close()
 print('EXPORTED SHOAL',tag,name,'faces',faces,round(time.time()-started,1),'s',flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 failed=[]
 for row in selected(args):
  try:generate(row,args)
  except Exception:
   traceback.print_exc();failed.append(row['tag'])
 if failed:raise RuntimeError('Failed: '+str(failed))
