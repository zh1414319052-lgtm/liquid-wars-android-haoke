# SPDX-License-Identifier: GPL-3.0-or-later
"""Construct true orthographic arenas from the chosen 03 master.
Blender -b --factory-startup --python-exit-code 1 --python coil.py -- 50
Static PBR + indirect lighting and contact shadows are UV-projected onto the
corresponding game meshes. The moving parts, collectible props and combat
lights are deliberately excluded from this bake.
"""
import sys,os,time,hashlib,math,traceback,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roster import *
import forge
import ecotone
import insignia
from forge import bpy,geometry,material,Vector,np
from keystones import *
def study():
 spec=importlib.util.spec_from_file_location("neonshop",HERE/"study/atelier.py")
 mod=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(mod)
 return mod
def setup(sc,count):
 sc.render.engine='CYCLES'
 pref=bpy.context.preferences.addons['cycles'].preferences
 gpu=False
 for backend in (['METAL'] if sys.platform=='darwin' else ['OPTIX','CUDA','HIP']):
  try:
   pref.compute_device_type=backend;pref.refresh_devices()
   for dev in pref.devices:dev.use=dev.type==backend
   gpu=any(dev.use for dev in pref.devices)
   if gpu:break
  except Exception:pass
 cy=sc.cycles
 cy.device='GPU' if gpu else 'CPU'
 cy.samples=count
 cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3
 cy.use_denoising=True;cy.blur_glossy=.78;cy.sample_clamp_indirect=5.
 cy.use_adaptive_sampling=True;cy.adaptive_threshold=.031;cy.adaptive_min_samples=5
 cy.caustics_refractive=False;cy.caustics_reflective=False
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 sc.render.film_transparent=False;sc.render.resolution_percentage=100
 sc.render.use_persistent_data=True
 sc.render.resolution_x=1600;sc.render.resolution_y=720
def palette03(ax,r):
 slots=json.loads((HERE/'study/forms.json').read_text())
 mats=[]
 for j,fields in enumerate(slots):
  name=fields.pop('name')
  if name=='Titanium':
   mats.append(ax.mottled(name,[(.23,'171a2c'),(.518,'212b45'),(.73,'343d53')],.583/20,.082,3.3,rough=.29,metal=.561,coat=.139))
  else:
   m=material(name,.4,False)
   surf=m.node_tree.nodes['Principled BSDF']
   for k,v in fields.items():surf.inputs[k].default_value=v
   mats.append(m)
 mats.append(ax.mottled("Shadow steel",[(.24,"101727"),(.543,"1b2438"),(.68,"202839")],.012,.061,1.4,rough=.545,metal=.32,coat=.034))
 return mats
def plate_template():
 rings=[];faces=[]
 for w,h,cut,z in [(1.6045,.972,.156,-.21),(1.6045,.972,.156,-.021),(1.5835,.951,.144,0)]:
  start=len(rings)
  for x,y in [(w-cut,h),(-w+cut,h),(-w,h-cut),(-w,-h+cut),(-w+cut,-h),(w-cut,-h),(w,-h+cut),(w,h-cut)]:rings.append([x,y,z])
  if start:
   for k in range(8):
    j=(k+1)%8
    faces+= [(start+k-8,start+j-8,start+j),(start+k-8,start+j,start+k)]
 for k in range(1,7):faces.append([16,16+k,17+k])
 return np.array(rings),np.array(faces)
def lod(ob,n):
 # Reduce repeated convex hardware once per fitting. Keep a second set of
 # full-resolution masters linked in the source scene.
 mod=ob.modifiers.new('Gameplay LOD','DECIMATE');mod.ratio=n
 mod.use_collapse_triangulate=True
 dg=bpy.context.evaluated_depsgraph_get()
 temp=ob.evaluated_get(dg);me=temp.to_mesh()
 p=np.empty((len(me.vertices),3),np.float32);f=np.empty((len(me.loop_triangles),3),np.int32)
 me.vertices.foreach_get('co',p.ravel());me.loop_triangles.foreach_get('vertices',f.ravel())
 temp.to_mesh_clear();ob.modifiers.remove(mod)
 return p,f
class Batch:
 def __init__(self):
  self.p=[];self.f=[];self.offset=0
 def append(self,pts,faces,at=(0,0,0),scale=1.,theta=0.):
  rot=np.array([[cos(theta),sin(theta),0],[-sin(theta),cos(theta),0],[0,0,1]])
  self.p.append((pts*scale)@rot+np.array(at));self.f.append(faces+self.offset);self.offset+=len(pts)
 def deliver(self,collection,name,m):
  return geometry(collection,name,np.vstack(self.p),np.vstack(self.f),m,uv=True)
def send(dst,meshes):
 bpy.ops.object.select_all(action='DESELECT')
 for ob in meshes:ob.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',export_materials='NONE',export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_texcoords=True,export_normals=True,export_animations=False,export_yup=True,use_selection=True)
 bpy.ops.object.select_all(action='DESELECT')
def generate(r,args):
 started=time.time();tag=r['tag'];row=stage(r)
 folder=OUTPUT/tag;key=r['key'];n=r['num']
 source=np.load(HERE/'study/forms.npz')
 forms={s:source[s] for s in source.files};source.close()
 D=np.load(folder/'frame.npz')
 room=D['room']
 def margin(x,z):
  if x<0 or x>1199 or z<0 or z>719:return max(-x,x-1199,-z,z-719,24.)
  return room[round(z),round(x)]
 def valid(x,z,w,h,d):
  return min(margin(x+i*w,z+j*h) for i in (-1,0,1)for j in (-1,0,1))>d
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;ax=study()
 draft='--draft' in args
 setup(sc,6 if draft else int(os.environ.get('BEAM_SAMPLES','20')))
 full=ax.scene(f"{tag}  {row['title']}",ev=-.25,amb=.271,sky='445776',look='AgX - Medium High Contrast')
 def camera(lab,x,z,span,cam=None):
  if cam is None:cam=ax.link(lab,bpy.data.cameras.new(lab))
  cam.name=cam.data.name=lab
  cam.location=(x,-z,1350);cam.rotation_euler=(0,0,0)
  cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.clip_start=1;cam.data.clip_end=3200
  return cam
 x0,z0=r['points'][7];cx,cz=r['points'][0]
 full=camera('Survey · 90°',600,360,764*20/9,full)
 detail=camera('Detail · 90°',x0,z0,222*20/9)
 live=camera('Channel · 90°',cx,cz,164*20/9)
 atlas=camera('Irradiance UV · 90°',600,360,1800)
 # Soft boxes follow the reference ratios. Auxiliary side banks keep the
 # outer lanes in view without flattening the key light.
 def boxes(x,z,gain=1.):
  for k,(pos,c,e,w,h) in enumerate([((-6,4,15),'8aabfc',1313,11,6),((8,4,6),'ff7ccb',359,11,1.84),((-4,-6,5.4),'49adfe',843,11,.69),((-3,12,9),'b8eafe',656,12,3)]):
   if key!=61:c=ecotone.light(r)[k]
   ax.lamp((x+20*pos[0],-z+20*pos[1],20*pos[2]),c,e*400*gain,w*20,h*20,at=(x,-z,0))
 for i in (-1,0,1):
  for j in (-1,0,1):boxes(600+i*462,360+j*302,.65 if i or j else .786)
 ax.lens(1.62,.307,.36,False)
 M=palette03(ax,r)
 back=ax.group("01  Anodised ground")
 rim=ax.group("02  Machined perimeter")
 craft=ax.group("03  "+r["landmark"])
 action=ax.group("04  Conductor pivots")
 mobile=ax.group("05  Mobile LOD · hidden in authoring view")
 def mesh(g,label,p,f,slots,colours=None,uv=False):
  ob=geometry(g,label,p,f,M[0],colors=colours,uv=uv)
  me=ob.data
  for mat in M[1:]:me.materials.append(mat)
  me.polygons.foreach_set('material_index',np.ascontiguousarray(slots,np.int32))
  return ob
 sendlist=[];pivots={}
 def put(g,name,proto,at,scale,ang=0.,red=False):
  k=(proto,red)
  if k not in masters:
   slots=forms[proto+'_m'].copy()
   if red:slots[slots==12]=6
   ob=mesh(g,name,forms[proto+'_p'],forms[proto+'_f'],slots)
   masters[k]=ob
  else:
   ob=bpy.data.objects.new(name,masters[k].data);g.objects.link(ob)
  ob.location=at;ob.scale=(scale,)*3;ob.rotation_euler.z=ang
  return ob
 masters={}
 floor=geometry(back,'Bed',[(-340,-880,-3.9),(1540,-880,-3.9),(1540,160,-3.9),(-340,160,-3.9)],[(0,1,2,3)],M[2],uv=True)
 sendlist.append(floor)
 # The nine stepped shoulders use exactly the navigable mask, including holes.
 wallmap=np.array([2,4,12,20,16,3,13] if key==61 else ecotone.materials(ax,r,M))
 crown=mesh(rim,'Crown',D['vert'],D['tris'],wallmap[D['mat']],uv=True)
 sendlist.append(crown)
 ground=Batch();cap=plate_template()
 for j in range(-13,14):
  for i in range(-15,16):
   x=600+i*64.8+32.4*(j%2);z=360+j*39.6
   if margin(x,z)>50:continue
   pt=(x,-z,0);angle=math.pi*((i+j*3)%4==0)
   put(back,'Ti panel','deck',pt,20.,angle)
   ground.append(*cap,pt,20.,angle)
 sendlist.append(ground.deliver(mobile,'Strata',M[18]))
 dial=mesh(back,'Dial',forms['dial_p']*20,forms['dial_f'],forms['dial_m'])
 dial.location=(cx,-cz,.29);sendlist.append(dial)
 trims=B()
 for side in (-1.,1.):
  for j in range(7):
   off=side*(3.93+j*.88)
   pts=[(off-.33*side,4.85*side),(off+.177*side,4.85*side),(off+1.444*side,3.573*side),(off+side*2.06,3.573*side)]
   trims.line([(cx+x*20,-cz+y*20,.59)for x,y in pts],.224,col('32618e'),4)
 detailmat=material('Bench enamel',.388,metal=.34)
 sendlist.append(geometry(back,'Traces',trims.v,trims.f,detailmat,colors=trims.c))
 boxes_lod=Batch();proxies={}
 filled=[]
 def fitting(proto,x,z,k,ang=0,red=False):
  at=(x,-z,18. if x<0 or x>1200 else 9.35)
  ob=put(rim,proto,proto,at,k,ang,red)
  if proto not in proxies:proxies[proto]=lod(ob,.19 if proto=='fan' else .17)
  boxes_lod.append(*proxies[proto],at,k,ang)
  filled.append((x,z,k*2.26))
 if key==61:
  for j in (-1,1):
   for i in range(-2,3):
    x=600+59.4*i;z=360+j*129
    fitting(('fan','grate','chevron')[(i+3+(j==1))%3],x,z,15.8,math.pi*(j==1),j==1)
   for ix in (-1,1):
    for a in (0,1):fitting('grate' if a else 'fan',600+ix*(76+50*a),360+j*190,12.5,math.pi*(j==1),j==1)
  for k in (-1,1):
   fitting('fan',600+k*358,360+k*180,18.6,0,k>0)
   fitting('chevron',600+k*297,360+k*102,9.,0,k>0)
   fitting('inductor',600+k*358,360+k*111,15.,0 if k>0 else math.pi,k>0)
   fitting('grate',600+k*294,360-k*145,15.2,0,k<0)
   fitting('fan',600+k*356,360-k*145,16.2,0,k<0)
  # Framed left and right power banks. Real stepped arrays made from
  # shields, bus bars, insulators, terminal sockets and recessed vents.
  service=B()
  deep=col('101932');edge=col('2d405c');ring=col('394763');ink=col('0c1220')
  for sign in (-1,1):
   glow=col('2275aa' if sign<0 else 'a93361')
   def q(x,y):return (600+(600+x)*sign,-360+y*sign)
   def poly(a,b,w,h,cut):
    return [q(a+x,b+y)for x,y in [(-w+cut,h),(-w,h-cut),(-w,-h+cut),(-w+cut,-h),(w-cut,-h),(w,-h+cut),(w,h-cut),(w-cut,h)]]
   for j in range(-3,4):
    cy=j*138.
    for d,top,tone in [(0,10.2,ink),(3.5,13.,edge),(5.,14.6,deep),(9.,15.5,ink),(10.8,17.,deep)]:
     service.slab(poly(86,cy,76-d,67-d,15),top-3.1,top,tone)
    for t in (-1,1):
     for v in (-1,1):
      service.column((*q(86+61*t,cy+49*v),17),[(0,3.5),(.82,3.5),(1.21,2.62)],[ink,ring],6)
    for y in range(-2,3):
     chain=[(24,cy+16+y*5.),(56,cy+16+y*5.),(86,cy-14+y*5.),(138,cy-14+y*5.)]
     service.line([(*q(*pt),17.72) for pt in chain],.85,edge if y else glow,5)
     for pos in [chain[0],chain[-1]]:service.column((*q(*pos),17.),[(0,2.34),(1.,2.34),(1.75,1.4)],[ink,ring],8)
    for k in range(3):
     service.bar((*q(112+k*8,cy+24),17.6),(*q(117+k*8,cy+39),17.6),2.67,ink,5)
    if j%2:
     fitting('fan',q(71,cy)[0],-q(71,cy)[1],24.,0.,sign>0)
   for i in range(6):
    x=177+8*i
    service.bar((*q(x,-520),15.),(*q(x,520),15.),3.58,edge if i%4 else ink,8)
   for i in range(25):
    y=39*i-476
    service.bar((*q(171,y),19.),(*q(224,y),19.),1.91,deep if i%3 else ring,5)
   for i in range(16):
    x=35+i*73
    for t,colr in [(0,ink),(4,edge),(5.4,deep)]:service.slab(poly(x-600,393,35-t,30-t,6),8,12+t,colr)
    for j in range(8):
     service.bar((*q(x-623+j*6.,385),17.),(*q(x-617+j*6.,404),17.),1.46,ink,4)
  sendlist.append(geometry(rim,'Terminals',service.v,service.f,detailmat,colors=service.c))
 # More irregular shorelines are fitted with hardware only where its
 # entire footprint is on the shoulder and away from the main bearing.
 rnd.seed(23710+n*9)
 for passno in range(3):
  for j in range(2200):
   if len(filled)>(56 if key==61 else 7):break
   x=rnd.randint(10,1190);z=rnd.randint(18,702)
   rad=([18.,13.,9.5] if key==61 else [12.,10.,8.])[passno]
   if not rad*2.1<margin(x,z)<rad*3.54 or math.hypot(x-x0,z-z0)<rad*2.25+49:continue
   if any(math.hypot(x-a,z-b)<w+rad*2.22 for a,b,w in filled):continue
   if not valid(x,z,rad*1.86,rad*1.43,8.8):continue
   fitting(one(['grate','chevron','fan']),x,z,rad,0 if z<360 else math.pi,z>=360)
 if filled:sendlist.append(boxes_lod.deliver(mobile,'Hardware',M[1]))
 if key!=61:
  land=ax.group("06  "+row['family']+" · bank")
  hp,hf,hc,grade,base,dist=ecotone.landscape(r,room,filled)
  rock=material('Coastal rock',.58,metal=.082)
  flake=material('Fracture crystal',.33,metal=.198)
  botany=material('Sapwood',.5,metal=.071)
  sendlist.append(geometry(land,'Foreshore',hp,hf,rock,colors=hc))
  crags,forest,emit=ecotone.outposts(r,grade,base,dist)
  sills=ecotone.mechanisms(r,room)
  if sills.f:sendlist.append(geometry(back,'Grooves',sills.v,sills.f,detailmat,colors=sills.c))
  if crags.f:sendlist.append(geometry(land,'Outcrops',crags.v,crags.f,flake,colors=crags.c))
  if forest.f:sendlist.append(geometry(land,'Canopy',forest.v,forest.f,botany,colors=forest.c))
  glow=ax.mat('Magnetic seam',r['colors'][-1],.289,.32,.15,e=1.37)
  if emit.f:sendlist.append(geometry(land,'Seams',emit.v,emit.f,glow))

 def register(ob,at):
  ob.location=at;sendlist.append(ob)
  pivots[ob.name]=dict(position=[round(at[0],4),round(at[2],4),round(-at[1],4)],rotation=0)
 def fitting_B(g,name,b,at,scale):
  q=B().add(b,scale=scale)
  ob=geometry(g,name,q.v,q.f,detailmat,colors=q.c,at=at)
  if g==action:register(ob,at)
  else:sendlist.append(ob)
  return ob
 rnd.seed(40933+n*667)
 pad=9.08
 if key==61:
  stator=B();spindle=B()
  iron=col('40517d');carbon=col('10192b');nickel=col('8695b7')
  ox=col('df8741');sun=col('fcca4a');aqua=col('38dfff');rose=col('fb3269')
  stator.column((0,0,0),[(-2,33),(2.5,32.9),(4,31.4),(5.1,30.3),(8.1,30.3),(9,29.8),(9.4,29.5),(10,28),(11,25),(11.5,23),(11.5,22),(8.5,20.5),(8.1,20)],[carbon,iron,carbon,nickel,iron,ox,iron,carbon,nickel,carbon,iron,carbon],36)
  for j in range(24):
   a=tau*j/24;tint=rose if j<12 else aqua
   stator.bar(flat(23.6,a,11.5),flat(27.9,a,10.8),1.57,iron,8)
   stator.bar(flat(24.6,a,13.),flat(26.9,a,12.63),.58,tint,6)
   if j%2:stator.column(flat(30.8,a,4.5),[(0,1.48),(3.,1.48),(3.8,1.12)],[carbon,nickel],6)
  stator.loop((0,0,9.4),20.2,.71,ox,n=40)
  stator.loop((0,0,11.84),21.7,.48,iron,n=40)
  for k,accent in enumerate((9,10)):
   for a0,radius,depth,weight in [(.065,31,6.9,.48),(.36,19.8,10.1,.49),(.12,18.5,11.2,.24)]:
    for end in range(3):
     arc=B()
     arc.line([flat(radius,tau*(k*.5+end/6+(.017+.122*i/14.)),depth)for i in range(15)],weight,(255,255,255),4)
     ob=geometry(craft,'Led strip',arc.v,arc.f,M[accent],at=(x0,-z0,pad))
     sendlist.append(ob)
  for j in range(9):
   a=tau*j/9.
   shape=[flat(6.5,a,0)[:2],flat(17.8,a+.16,0)[:2],flat(17.1,a+.397,0)[:2],flat(6.1,a+.76,0)[:2]]
   spindle.slab(shape,-1.,1.,iron if j%3 else nickel)
   spindle.bar(flat(6.,a,1.2),flat(17.8,a+.16,1.2),.45,ox if j%3 else aqua,5)
  spindle.column((0,0,0),[(0,7.6),(2,7.6),(2.6,6.9),(3.6,6.6),(3.9,5.9),(4.2,5.66)],[carbon,iron,nickel,ox,carbon],12)
  spindle.shard((0,0,4),5.24,6.4,aqua,0,0,6)
  hub,axis=(0,0,10.8),3
  scl=.921
 else:
  stator,spindle,hub,axis=feature(r,row)
  scl=1.04 if key in (4,55,56,57,60,2) else 1.19
 fitting_B(craft,'Monument',stator,(x0,-z0,pad),scl)
 if axis:fitting_B(action,['','AxleX','AxleY','AxleZ'][axis],spindle,(x0+hub[0]*scl,-z0+hub[1]*scl,pad+hub[2]*scl),scl)
 if key==61:
  P,F,Q=[forms['power_'+v]for v in 'pfm']
  tints=np.zeros((len(P),3),'f')
  for i,s in [(4,'4a3e52'),(5,'fffed1'),(7,'1b182a'),(8,'ec8717'),(16,'634644'),(19,'ffbb42')]:
   tints[F[Q==i]]=col(s)
  for j,(east,south) in enumerate(r['points'][5:7]):
   ob=mesh(action,'Charm'+str(j),P*16,F,Q,tints)
   register(ob,(east,-south,4.8))
 else:
  model=insignia.make(n,.51)
  metals=insignia.materials()
  for j,(east,south) in enumerate(r['points'][5:7]):
   where=(east,-south,6.8)
   if j==0:
    piece=model.object(action,'Charm0',metals,where,True)
   else:
    piece=bpy.data.objects.new('Charm1',piece.data)
    action.objects.link(piece)
   register(piece,where)
 assert len(pivots)==2+int(axis!=0)
 # Preserve exact transforms and per-face tint on moving meshes. Strip
 # offline-only node graphs from the GLB to avoid duplicate project shaders.
 dst=GFX/f'bay{tag}.glb'
 send(dst,sendlist)
 faces=sum(sum(len(p.vertices)-2 for p in ob.data.polygons)for ob in sendlist)
 mobile.hide_render=mobile.hide_viewport=True
 sc.camera=full
 sc.render.filepath='//reference.png'
 bpy.context.preferences.filepaths.save_version=0
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=4800;sp.clip_start=1;sp.overlay.show_overlays=False
 bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/(tag+'_'+r['name']+'.blend')),compress=True)
 record=dict(id=n,key=key,title=r['title'],name=r['name'],landmark=r['landmark'],monument=[x0,pad,z0],axis=axis,pivots=pivots,triangles=faces,
  camera='orthographic',tilt=90,resolution=[1600,720],extent=[764,222,164],atlas=[1800,1008],
  meshes=[o.name for o in sendlist],fittings=len(filled),geometry_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
  collision_sha256=hashlib.sha256((RULES/f'bay{tag}.bin').read_bytes()).hexdigest())
 (SCENES/(tag+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2))
 print('GAME GEOMETRY',tag,faces,len(sendlist),len(filled),sc.cycles.device,flush=True)
 def shoot(label,cm):
  sc.camera=cm;sc.render.filepath=str(folder/(label+'.png'))
  bpy.ops.render.render(write_still=True)
  print('CAMERA',tag,label,round(time.time()-started,2),flush=True)
 action.hide_render=True
 sc.render.resolution_x,sc.render.resolution_y=(1800,1008) if draft else (3600,2016)
 if '--refit' in args:
  # On a tool-only edit the animated collection never appears in the
  # irradiance pass. Refuse to reuse an absent or low-resolution atlas.
  import struct
  with open(folder/'uv.png','rb') as png:
   assert struct.unpack('>II',png.read(24)[16:24])==(3600,2016)
 else:shoot('uv',atlas)
 action.hide_render=False
 sc.render.resolution_x,sc.render.resolution_y=1600,720
 sc.cycles.samples=6 if draft else int(os.environ.get('REF_SAMPLES','13'))
 for label,cm in [('full',full),('detail',detail),('channel',live)]:
  if label=='channel' and key!=61 and '--channel' not in args:continue
  shoot('reference-'+label,cm)
 D.close()
 print('EXPORTED COILS',tag,r['name'],'triangles',faces,round(time.time()-started,2),'s',flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
 failed=[]
 for r in selected(args):
  try:generate(r,args)
  except Exception:
   traceback.print_exc();failed.append(r['tag'])
 if failed:raise RuntimeError('Failed: '+str(failed))
