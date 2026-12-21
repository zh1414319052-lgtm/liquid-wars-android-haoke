# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the editable diorama, its own camera references, and modular render meshes.
Blender 5.2.0 LTS (factory defaults, no extension required). Run after design.py.
"""
from pathlib import Path
from math import sin,cos,pi,radians,sqrt
from mathutils import Vector,Matrix
import bpy, math, numpy as np, random, json, sys
A=Path(__file__).resolve().parent
ROOT=A.parents[2]
STAGE=ROOT/'app/fjord/art'
CACHE=A/'build'
D=np.load(CACHE/'terrain.npz')
FIELD=D['height'];DIST=D['distance']
rnd=random.Random(1219)
R=rnd.uniform; tau=pi*2
PX,PY=300,144
def h(x,z):return float(FIELD[max(0,min(1007,round(z)+PY)),max(0,min(1799,round(x)+PX))])
def dist(x,z):return float(DIST[max(0,min(1007,round(z)+PY)),max(0,min(1799,round(x)+PX))])
def linear(n):
 x=min(1,max(0,n/255.))
 return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def lin(c):return (*(linear(float(i)) for i in c),1.)
def times(c,q):return tuple(max(0,min(253,i*q)) for i in c)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
static=bpy.data.collections.new('01  Ice shelves & navigation beacons')
dynamic=bpy.data.collections.new('02  Interactive · local origins')
lighting=bpy.data.collections.new('03  Presentation & lights')
for col in (static,dynamic,lighting):scene.collection.children.link(col)
def material(name,rough=.6,tex=None,normal=None,vertex=False,metal=0.):
 m=bpy.data.materials.new(name)
 if m.node_tree is None:m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links
 bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if tex:
  n=nodes.new('ShaderNodeTexImage');n.location=(-600,200);n.image=bpy.data.images.load(str(STAGE/tex));links.new(n.outputs[0],bs.inputs['Base Color'])
 if normal:
  n=nodes.new('ShaderNodeTexImage');n.location=(-700,-200);n.image=bpy.data.images.load(str(STAGE/normal));n.image.colorspace_settings.name='Non-Color'
  t=nodes.new('ShaderNodeNormalMap');t.location=(-390,-210);t.inputs[0].default_value=.42;links.new(n.outputs[0],t.inputs[1]);links.new(t.outputs[0],bs.inputs['Normal'])
 if vertex:
  v=nodes.new('ShaderNodeVertexColor');v.layer_name='Tint';v.location=(-505,135);links.new(v.outputs[0],bs.inputs['Base Color'])
 return m
def geometry(name,verts,faces,mat,uv=False,colors=None,smooth=False,group=static,loc=(0,0,0)):
 me=bpy.data.meshes.new(name)
 me.from_pydata(verts,[],faces)
 me.update()
 if uv:
  uvl=me.uv_layers.new(name='Topographic')
  ids=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',ids)
  poss=np.array(verts,dtype='f')
  t=poss[ids,:2]
  t[:,0]=(t[:,0]+PX)/1800
  t[:,1]=(t[:,1]+864)/1008
  uvl.data.foreach_set('uv',t.astype('f').ravel())
 if colors is not None:
  c=me.color_attributes.new('Tint','FLOAT_COLOR','POINT')
  rgb=np.clip(np.array(colors,dtype='f')/255.,0,1)
  data=np.ones((len(verts),4),dtype='f')
  data[:,:3]=np.where(rgb>.04045,((rgb+.055)/1.055)**2.4,rgb/12.92)
  c.data.foreach_set('color',data.ravel())
  me.color_attributes.active_color=c
 if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
 me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);group.objects.link(ob);ob.location=loc
 return ob
ice=material('Sapphire snow • fine pressure faults',.67,'shelf.png','facets.png')
rock=material('Blue stratified ice',.46,vertex=True)
fin=material('Faceted columnar quartz',.27,vertex=True,metal=.13)
brass=material('Signal bronze • enamel',.34,vertex=True,metal=.29)
sea=material('Deep sound • coastal shadows',.43,'sea_color.png')
geometry('IceCaps',D['verts'].tolist(),D['faces'].tolist(),ice,uv=True,smooth=True)
# Correct cliff winding with the local wet-side gradient.
cv=D['cliff'];cf=D['wallfaces'].copy()
mid=cv[cf].mean(axis=1)
facing=np.cross(cv[cf[:,1]]-cv[cf[:,0]],cv[cf[:,2]]-cv[cf[:,0]])
facing/=np.maximum(np.linalg.norm(facing,axis=1,keepdims=True),1e-6)
for i,((x,y,z),n) in enumerate(zip(mid,facing)):
 if dist(x+n[0]*3,-y-n[1]*3)<dist(x-n[0]*3,-y+n[1]*3):cf[i]=cf[i,::-1]
geometry('BlueStrata',cv.tolist(),cf.tolist(),rock,colors=D['wallcolor'])
geometry('CalmSound',[(-300,-864,0),(1500,-864,0),(1500,144,0),(-300,144,0)],[(0,1,2,3)],sea,uv=True)
class Builder:
 def __init__(self):self.v=[];self.f=[];self.cs=[]
 def face(self,points,color):
  offset=len(self.v)
  self.v.extend(points);self.f.append(tuple(range(offset,offset+len(points))))
  if type(color[0]) in [list,tuple]:self.cs.extend(color)
  else:self.cs.extend([color]*len(points))
 def obj(self,name,mat=fin,**kw):
  return geometry(name,self.v,self.f,mat,colors=self.cs,**kw)
 def lathe(self,c,axis,rings,palette,n=12,angle=0,caps=True,sides=None):
  # Sections listed from base to tip. Local origin is always the interactive pivot.
  c=Vector(c);axis=Vector(axis).normalized();a=axis.orthogonal().normalized();b=axis.cross(a).normalized()
  if abs(axis.z)>.999:a=Vector((1,0,0));b=axis.cross(a)
  unit=[a*cos(angle+tau*j/n)+b*sin(angle+tau*j/n) for j in range(n)]
  loops=[[c+axis*t+dir*r for dir in unit] for (t,r) in rings]
  for k,(low,high) in enumerate(zip(loops,loops[1:])):
   for i in range(n):
    if sides and i not in sides:continue
    j=(i+1)%n
    col=palette[min(k,len(palette)-1)]
    self.face([low[i],low[j],high[j],high[i]],times(col,1.025 if i%2 else .95))
  if caps:self.face(loops[0][::-1],palette[0]);self.face(loops[-1],palette[-1])
 def bar(self,p,q,r,color,n=6):
  t=Vector(q)-Vector(p)
  self.lathe(p,t,[(0,r),(t.length,r)],[color],n)
 def torus(self,c,ax,rad,tube,col,n=24,m=6,frac=1,phase=0):
  a=Vector(ax).normalized();b=a.orthogonal().normalized();d=a.cross(b).normalized()
  c=Vector(c)
  def ring(f):
   v=b*cos(f)+d*sin(f)
   return [c+(rad+tube*cos(tau*j/m))*v+a*(tube*sin(tau*j/m)) for j in range(m)]
  last=ring(phase)
  for i in range(n):
   curr=ring(phase+frac*tau*(i+1)/n)
   for j in range(m):
    j2=(j+1)%m
    self.face([last[j],curr[j],curr[j2],last[j2]],col)
   last=curr
 def shard(self,x,z,base,rad,length,dx=0,dz=0,deep=False):
  n=rnd.randint(4,6);rot=R(0,pi)
  colors=[(47,105,155),(53,139,180),(86,166,199),(150,206,222),(109,186,212),(53,128,173)]
  if deep:colors=[(24,68,106),(21,89,136),(42,107,152),(54,137,177),(42,107,161),(35,86,136)]
  ray=[Vector((cos(rot+i*tau/n),sin(rot+i*tau/n),0))*R(.74,1.16) for i in range(n)]
  lo=[Vector((x,-z,base))+r*rad for r in ray]
  hi=[Vector((x+dx*.65,-z-dz*.65,base+length*R(.62,.88)))+r*rad*R(.48,.78) for r in ray]
  top=Vector((x+dx,-z-dz,base+length))
  tint=R(.80,1.08)
  for j in range(n):
   k=(j+1)%n;col=times(colors[(j+2)%6],tint)
   self.face([lo[j],lo[k],hi[k],hi[j]],[times(col,.56),times(col,.72),times(col,1.12),col])
   self.face([hi[j],hi[k],top],times((177,216,228) if not deep else (96,168,196),R(.76,1.07)))
 def block(self,coords,top,bot,col,alpha=1.):
  xy=[(x,-z) for x,z in coords]
  area=sum(x*v-y*u for (x,y),(u,v) in zip(xy,xy[1:]+xy[:1]))
  if area<0:xy=xy[::-1]
  base=[(x,y,bot) for x,y in xy];cap=[(x,y,top) for x,y in xy]
  self.face(cap,col);self.face(base[::-1],times(col,.37))
  for j in range(len(xy)):
   k=(j+1)%len(xy)
   self.face([base[j],base[k],cap[k],cap[j]],times(col,alpha*R(.51,.77)))
# Hero clusters, asymmetrical ice granite outcrops. Only on land.
b=Builder()
for cx,cz,s in [(610,348,1.26),(662,379,.85),(562,330,.57),(721,305,.8),(736,100,.7),(267,395,.54),(367,89,.87),(975,573,1.08),(107,618,.98),(1240,228,1.4),(-62,300,1.31),(475,69,1),(825,703,1),(35,28,1.2),(1036,190,.6),(995,96,.5),(1212,572,1.5)]:
 for j in range(19):
  a=R(0,tau);l=0 if j==0 else R(3,55)*s
  x=cx+sin(a)*l;z=cz+cos(a)*l*.68;k=max(.12,1.-l/(s*58))
  if dist(x,z)>-13:continue
  b.shard(x,z,h(x,z)-9,s*R(8,17)*k+3,R(48,80)*s*k+9,s*R(5,24),R(-9,9),j%7==0)
for k in range(1100):
 x=R(-125,1325);z=R(-75,787)
 if not -82<dist(x,z)<-8:continue
 r=R(1.6,7.1)
 b.shard(x,z,h(x,z)-3.7,r,R(4.9,17),R(-2,5),R(-1,1),k%5==0)
b.obj('RimeClusters')
# Floating ice chips, foot rubble and pressure bands.
b=Builder()
for j in range(2400):
 x=R(10,1190);z=R(15,705)
 if not 2<dist(x,z)<14 or (373<x<675 and 171<z<312):continue
 r=R(.7,3.2);n=rnd.randint(4,6);a=R(0,tau)
 coords=[(x+cos(a+tau*i/n)*r*1.29,z+sin(a+tau*i/n)*r*.78) for i in range(n)]
 b.block(coords,R(.22,1.32),-.45,times((118,185,204),R(.6,1.25)))
b.obj('TideChips')
# Navigation landmarks. Polished brass over dark blue-grey enamel, no team colour ambiguity.
dark=(29,58,78); navy=(18,46,72);teal=(49,128,156);amber=(228,158,65);gold=(255,211,119);pale=(255,240,176)
silver=(211,233,237);aqua=(40,226,223);mint=(58,242,151);red=(255,85,64)
up=(0,0,1)
b=Builder()
# Bridge pylons touch shore. Low amber reflectors at the waterline.
for x in [443,636]:
 for z in [192,292]:
  base=max(1,h(x,z)-5)
  b.lathe((x,-z,0),up,[(-2,10),(base+1,10),(base+3,8),(base+5,7),(base+7,5),(base+18,4),(base+22,6),(base+23,6),(base+25,3)],[navy,teal,silver,dark,navy,amber,gold,aqua],8,pi/8)
  b.lathe((x,-z,base+25),up,[(0,2.9),(7,3.1),(11,.5)],[aqua,silver],6)
  for s in [-1,1]:
   b.bar((x+s*7,-z,base+5),(x+s*4,-z,base+18),.9,gold)
for x,z in [(955,257),(1034,316),(1000,404),(919,401),(891,318)]:
 # Partially submerged, slim and low. The territory radius is drawn by the shader.
 b.lathe((x,-z,0),up,[(-.7,4),(2.1,4.6),(3.5,3.5),(5,3.5),(5.5,2.6)],[navy,amber,gold,pale],8)
# A ruined circular observatory above the glacier: a fixed point of orientation in the distance.
for x,z,size in [(685,353,.88),(306,98,.62),(996,616,.52)]:
 offset=h(x,z)
 if dist(x,z)>-16:continue
 def ring(steps,pal):
  b.lathe((x,-z,offset),up,[(level*size,r*size) for level,r in steps],pal,14)
 ring([(-19,23),(3,23),(4,23),(6,20),(8,20),(11,16),(14,15),(14.7,12)],[navy,amber,teal,navy,(156,198,220),dark,teal])
 ring([(14,8),(16,7),(29,6),(30,6),(32,7),(37,4),(40,4),(45,1)],[gold,navy,amber,gold,teal,aqua,silver])
 for j in range(8):
  a=tau*j/8;ax=x+cos(a)*19*size;az=z+sin(a)*19*size
  ht=R(5,22) if j%3 else 36
  b.lathe((ax,-az,offset),up,[(5*size,3*size),((ht+6)*size,2*size),((ht+7)*size,2.7*size),((ht+9)*size,1*size)],[dark,amber,silver],5)
b.obj('WatchFires',brass)
sys.path.insert(0,str(A))
from outposts import add_outposts
add_outposts(Builder,h,dist,brass,rock)
groups=[]
def packed(name,b,x,z,up0=0,mat=brass):
 ob=b.obj(name,mat,group=dynamic,loc=(x,-z,up0))
 groups.append((name,ob,(x,up0,z)))
 return ob
# Set of physical slabs; the joints mate at rest, each block rolls about its own centroid.
joins=[[i*23.25-93.+(R(-5,5) if i not in [0,8] else 0) for j in range(5)] for i in range(9)]
for i in range(8):
 b=Builder()
 cx=540+(i-3.5)*23.25
 for j in range(4):
  x1=540+joins[i][j]-cx;x2=540+joins[i+1][j]-cx
  x3=540+joins[i+1][j+1]-cx;x4=540+joins[i][j+1]-cx
  z=-42+j*21
  b.block([(x1+.29,z+.32),(x2-.27,z+.32),(x3-.23,z+20.71),(x4+.24,z+20.71)],1+R(-.14,.15),-6.8,times((92,171,196) if j in (0,3) else (132,201,218),R(.86,1.06)))
 for dsign in [-1,1]:
  z=dsign*35
  b.block([(-6,z-.56),(5,z-.56),(7,z+.56),(-7,z+.56)],1.22,.86,(233,247,221))
  b.block([(-1.3,z-2.5),(1.4,z),(-1.3,z+2.5),(-3.8,z)],1.28,.96,gold)
 packed('Slab%02d'%i,b,cx,242,mat=rock)
# Beacon. Its separate animated cage does not own the capture radius.
b=Builder()
b.lathe((0,0,0),up,[(-1,15),(1.2,15),(2,14),(4,14),(4.4,11),(6,9),(8,8),(8.5,4),(14,3)],[navy,amber,navy,teal,navy,gold,dark,gold],12)
for j in range(4):
 a=pi*.25+tau*j/4;v=Vector((cos(a),sin(a),0))
 b.bar(v*10+Vector((0,0,4)),v*14+Vector((0,0,20)),1.3,amber)
 b.bar(v*14+Vector((0,0,20)),v*10+Vector((0,0,28)),.72,gold)
b.lathe((0,0,0),up,[(12,.4),(20,6.2),(23,6.2),(34,.4)],[amber,pale,gold],6,pi/6)
b.torus((0,0,22),(0,1,.42),13,.83,gold)
packed('EastLantern',b,968,337)
# Anchor: ring, crossbar, shank and curved arms with spade flukes.
b=Builder()
b.torus((0,10,0),up,4.2,1.39,pale,24)
b.lathe((0,-12,0),(0,1,0),[(0,1.7),(10,2.2),(12,2.65),(13,2.65),(19,1.8)],[amber,gold,pale,gold],8)
b.bar((-8,4,0),(8,4,0),1.38,gold,8)
for side in [-1,1]:
 b.block([(side*x,y) for x,y in [(0,11),(6,8),(7,11),(0,14)]],1.46,-1.5,gold)
 b.block([(side*x,y) for x,y in [(5,9),(9,5),(12,6),(7,11)]],1.45,-1.45,gold)
 b.block([(side*x,y) for x,y in [(6.5,4.8),(13.6,.5),(14,8)]],1.8,-1.6,pale)
b.torus((0,0,-3.2),up,19,1.1,amber,32)
packed('IceAnchor',b,357,245,12)
b=Builder()
for y in [-9,1]:
 for s in [-1,1]:
  b.block([(0,y-5),(s*12,y+2),(s*12,y+8),(0,y+1)],2,-2, (86,255,237) if y<0 else (77,178,251))
b.torus((0,0,-3.2),up,18.5,1.1,(76,228,224),32)
packed('Surge',b,478,481,12)
# Reference lighting always in the editable .blend. Camera expressed as Godot KEEP_HEIGHT.
world=scene.world=bpy.data.worlds.new('Polar sky')
if world.node_tree is None:world.use_nodes=True
sky=world.node_tree.nodes['Background'];sky.inputs['Color'].default_value=(.54,.73,.97,1);sky.inputs['Strength'].default_value=.62
sun_data=bpy.data.lights.new('Sky key','SUN');sun_data.energy=2.35
sun_data.angle=radians(8);sun_data.color=(1,.962,.88)
sun=bpy.data.objects.new('Sky key',sun_data);lighting.objects.link(sun)
sun.location=(-450,510,900);sun.rotation_euler=Vector((.82,-.57,-1.29)).to_track_quat('-Z','Y').to_euler()
def shot(name,cx,cz,fov,tilt,heading=0):
 data=bpy.data.cameras.new(name);cam=bpy.data.objects.new(name,data);lighting.objects.link(cam)
 a=radians(tilt);yy=radians(heading)
 cam.location=Vector((cx,-cz,0))+Vector((sin(yy)*cos(a),-cos(yy)*cos(a),sin(a)))*1350
 cam.rotation_euler=(Vector((cx,-cz,0))-cam.location).to_track_quat('-Z','Y').to_euler()
 data.type='ORTHO';data.ortho_scale=fov*20/9;data.clip_start=1;data.clip_end=3200
 return cam
cam=shot('01 Full · 20 by 9',600,360,648,62)
close=shot('02 Pressure ridge',578,259,254,47)
scene.camera=cam
scene.render.engine='CYCLES'
scene.cycles.device='CPU';scene.cycles.samples=6;scene.cycles.max_bounces=3
scene.cycles.use_denoising=True
scene.render.resolution_x=1800;scene.render.resolution_y=810;scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=0
scene.render.image_settings.file_format='PNG'
def export(g,name):
 bpy.ops.object.select_all(action='DESELECT')
 for o in g:o.select_set(True)
 bpy.context.view_layer.objects.active=g[0]
 bpy.ops.export_scene.gltf(filepath=str(STAGE/(name+'.glb')),export_format='GLB',export_materials='NONE',export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_texcoords=True,export_normals=True,export_animations=False,export_yup=True,use_selection=True)
export(list(static.objects),'shelves')
# Positions carried by nodes. Mesh vertices are local, e.g. each of the eight bridge leaves has its own hinge.
export(list(dynamic.objects),'mechanisms')
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.file.pack_all()
scene.render.filepath='//reference.png'
bpy.context.preferences.filepaths.save_version=0
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=4800;sp.clip_start=1
   sp.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(A/'Fjord.blend'),compress=True)
(A/'manifest.json').write_text(json.dumps(dict(title='Fjord / 冰裂峡湾',coordinate='position in cells [X, height, Z], origin NW',axes='Blender X,-Z,Y',license='New content GPL-3.0-or-later. Original procedural meshes, audio & textures. No stock assets.',camera=[600,360,648,62,20/9],sun=[-.82,1.29,-.57],pivots={name:pos for name,_,pos in groups}),ensure_ascii=False,indent=2))
if '--render-reference' in sys.argv:
 for q,cm in [('full',cam),('detail',close)]:
  scene.camera=cm;scene.render.filepath=str(CACHE/('reference-'+q+'.png'))
  bpy.ops.render.render(write_still=True)
