"""Local Blender 5.2 art-direction studies for Liquid Wars. Z is up.
Geometry and textures procedural. Every scene is self-contained on save.
Run via render.py in the same directory. Units are arbitrary arena units."""
import bpy, bmesh, sys, math, os, time, json, itertools
from pathlib import Path
import numpy as np
from mathutils import Vector as V, Matrix as X, Euler, Quaternion as Q
from math import cos,sin,atan,atan2,sqrt,asin,exp,pi,acos,radians as rad,floor,tau,ceil
import random as rand
R=rand.random
U=rand.uniform
choice=rand.choice
Z=V((0,0,1));X0=V((1,0,0));Y=V((0,1,0));O=V()
SC=bpy.context.scene
bin=SC.collection
cache={}
pitch=90
cam=None
grp={}
def group(name):
    global bin
    if name in grp:bin=grp[name];return bin
    bin=bpy.data.collections.new(name);SC.collection.children.link(bin)
    grp[name]=bin
    return bin
def link(name,dat,p=(0,0,0),rot=None,sc=None):
    o=bpy.data.objects.new(name,dat)
    bin.objects.link(o)
    o.location=p
    if sc is not None:o.scale=(sc,sc,sc) if isinstance(sc,(float,int,np.floating)) else sc
    if rot is not None:
        if isinstance(rot,X):rot=rot.to_quaternion()
        if isinstance(rot,Q):
            o.rotation_mode='QUATERNION';o.rotation_quaternion=rot
        elif isinstance(rot,(int,float,np.floating)):o.rotation_euler[2]=rot
        else:o.rotation_euler=rot
    return o
def rgb(col):
    if isinstance(col,str):
        if col[0]=='#':col=col[1:]
        vals=[int(col[i:i+2],16)/255 for i in (0,2,4)]
        return (*[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)for x in vals],1.)
    return tuple(col[:3])+(1.,)
def fade(a,b,k):return tuple(x*(1-k)+y*k for x,y in zip(rgb(a),rgb(b)))
def clamp(x,l=0.,h=1.):return min(h,max(l,x))
def lerp(x,y,k):return x+(y-x)*k
def ss(a,b,x):
    k=clamp((x-a)/(b-a));return k*k*(3-2*k)
def vec(a,r=1.,z=0.):return V((r*cos(a),r*sin(a),z))
def uv(p,z=.0):return V((p[0],p[1],p[2] if len(p)>2 else z))
def twin(p):return (p[0],p[1])
def node(g,typ,x,y):
    n=g.nodes.new(typ);n.location=x,y;return n
def wire(g,a,b):g.links.new(a,b);return a
def hues(g,stops,x=-250,y=100):
    n=node(g,'ShaderNodeValToRGB',x,y)
    r=n.color_ramp
    r.elements[0].position=stops[0][0];r.elements[0].color=rgb(stops[0][1])
    r.elements[1].position=stops[-1][0];r.elements[1].color=rgb(stops[-1][1])
    for k,c in stops[1:-1]:r.elements.new(k).color=rgb(c)
    return n
def product(g,out,scale,x,y):
    n=node(g,'ShaderNodeVectorMath',x,y);n.operation='MULTIPLY'
    n.inputs[1].default_value=scale
    wire(g,out,n.inputs[0]);return n.outputs[0]
def noise(g,scale,detail=4.,rough=.61,warp=.13,point=None,x=-640,y=240):
    n=node(g,'ShaderNodeTexNoise',x,y)
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=detail
    n.inputs['Roughness'].default_value=rough
    n.inputs['Distortion'].default_value=warp
    if point is not None:wire(g,point,n.inputs['Vector'])
    return n.outputs['Fac']
def mix(g,a,b,weight,op='MIX',x=-255,y=-260):
    n=node(g,'ShaderNodeMixRGB',x,y);n.blend_type=op
    for i,v in enumerate([weight,a,b]):
        if isinstance(v,bpy.types.NodeSocket):wire(g,v,n.inputs[i])
        else:n.inputs[i].default_value=v if not i else rgb(v)
    return n.outputs[0]
def surface(m):return m.node_tree.nodes.get('Principled BSDF')
def height(g,b,out,depth,weight=.36,x=-355,y=-275):
    n=node(g,'ShaderNodeBump',x,y)
    n.inputs['Strength'].default_value=weight;n.inputs['Distance'].default_value=depth
    wire(g,out,n.inputs['Height']);wire(g,n.outputs[0],b.inputs['Normal'])
    return n
def mat(name,c,rough=.44,metal=0.,coat=0.,glass=0.,ior=1.45,emit=None,e=0.,sub=.0,spec=.5,sheen=0.,film=0.,thin=False):
    m=bpy.data.materials.new(name)
    if not m.node_tree:m.use_nodes=True
    b=surface(m)
    b.location=(110,130);m.node_tree.nodes.get('Material Output').location=(423,130)
    m.diffuse_color=rgb(c);m.roughness=rough;m.metallic=metal
    for a,v in [('Base Color',rgb(c)),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),
     ('Coat Roughness',clamp(rough*.48,.034,.28)),('IOR',ior),('Transmission Weight',glass),
     ('Subsurface Weight',sub),('Subsurface Scale',.137),('Specular IOR Level',spec),
     ('Emission Color',rgb(c if emit is None else emit)),('Emission Strength',e),
     ('Sheen Weight',sheen),('Thin Film Thickness',film),('Thin Wall',thin)]:b.inputs[a].default_value=v
    return m
def mottled(name,colors,scale=1.,bump=.01,grain=14.,grainweight=.48,detail=5,warp=.22,stretch=None,point='Position',**kw):
    m=mat(name,colors[0][1],**kw)
    g=m.node_tree;b=surface(m)
    coord=node(g,'ShaderNodeNewGeometry' if point=='Position' else 'ShaderNodeTexCoord',-1190,130).outputs[point]
    if stretch is not None:coord=product(g,coord,stretch,-990,130)
    f=noise(g,scale,detail,.63,warp,coord,-740,230)
    n=hues(g,colors,-434,230);wire(g,f,n.inputs[0]);wire(g,n.outputs[0],b.inputs['Base Color'])
    if bump>0:
        bumps=noise(g,grain,4,.67,.1,coord,-750,-170)
        height(g,b,bumps,bump,grainweight,-410,-134)
    return m
def rim(m,c,power=1.,edge=.13,wide=.61,source=None):
    g=m.node_tree;b=surface(m)
    f=node(g,'ShaderNodeLayerWeight',-859,-584);f.inputs[0].default_value=.41
    n=hues(g,[(0.,(0,0,0)),(edge,(0,0,0)),(wide,c),(1.,c)],-639,-535)
    wire(g,f.outputs['Facing'],n.inputs[0])
    socket=n.outputs[0]
    if source is not None:socket=mix(g,socket,source,1.,'ADD',-280,-567)
    wire(g,socket,b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=power
    return m
def fresnel(m,c,power=.74,start=.1,full=.76):
    g=m.node_tree;b=surface(m); f=node(g,'ShaderNodeFresnel',-830,-607);f.inputs[0].default_value=1.42
    n=hues(g,[(0.,(0,0,0)),(start,(0,0,0)),(full,c),(1.,c)],-488,-525)
    wire(g,f.outputs[0],n.inputs[0]);wire(g,n.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=power
    return m
def translucent(m,alpha=.75,tint="ffffff"):
    g=m.node_tree;out=g.nodes.get('Material Output');b=surface(m)
    out.location=(804,173)
    mask=node(g,'ShaderNodeBsdfTransparent',110,371);mask.inputs[0].default_value=rgb(tint)
    mix=node(g,'ShaderNodeMixShader',478,239);mix.inputs[0].default_value=alpha
    wire(g,mask.outputs[0],mix.inputs[1]);wire(g,b.outputs[0],mix.inputs[2]);wire(g,mix.outputs[0],out.inputs['Surface'])
    return m
def material(me,m):
    if m is None:return
    for a in (m if isinstance(m,(list,tuple)) else [m]):me.materials.append(a)
def geom(name,verts,faces,m,smooth=False,idx=None):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces);me.update()
    material(me,m)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),np.bool_))
    if idx is not None:me.polygons.foreach_set('material_index',np.array(idx,np.int32))
    return me
def fillet(o,b=.04,seg=3,angle=.34,weight=True):
    if b<=0:return o
    md=o.modifiers.new('Round edges','BEVEL');md.width=b;md.segments=seg;md.use_clamp_overlap=True;md.limit_method='ANGLE';md.angle_limit=angle
    if weight:
        md.harden_normals=True
        n=o.modifiers.new('Weighted faces','WEIGHTED_NORMAL');n.keep_sharp=True
    return o
def mesh(name,verts,faces,m,smooth=False,idx=None,bevel=0.,seg=3,p=(0,0,0),rot=None):
    return fillet(link(name,geom(name,verts,faces,m,smooth,idx),p,rot),bevel,seg)
def solid(name,create,m,smooth=False):
    bm=bmesh.new()
    create(bm)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();material(me,m)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),np.bool_))
    return me
def orb(p,r,m,n=24,rot=None,name='Bead'):
    k=('orb',m.name,n)
    if k not in cache:
        cache[k]=solid(m.name+' / round',lambda bm:bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2,radius=1.),m,True)
    return link(name,cache[k],p,rot,r)
def ico(p,r,m,n=2,rot=None,name='Chip',smooth=False):
    k=('ico',m.name,n,smooth)
    if k not in cache:
        cache[k]=solid(m.name+' / grain',lambda bm:bmesh.ops.create_icosphere(bm,subdivisions=n,radius=1.),m,smooth)
    return link(name,cache[k],p,rot,r)
def box(p,size,m,bevel=0.,rot=None,name='Block',seg=3):
    k=('box',m.name,*[round(a,6) for a in size])
    if k not in cache:
        cache[k]=solid(m.name+' / square',lambda bm:bmesh.ops.create_cube(bm,size=1.,matrix=X.Diagonal((*size,1.))),m)
    return fillet(link(name,cache[k],p,rot),bevel,seg)
def disc(p,r,h,m,top=None,bevel=.0,n=48,rot=None,name='Disc'):
    rt=r if top is None else top
    k=('disc',m.name,n,round(rt,6),round(r,6),round(h,6))
    if k not in cache:
        cache[k]=solid(m.name+' / cylinder',lambda bm:bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r,radius2=rt,depth=h),m)
        if n>=20:
            for poly in cache[k].polygons:poly.use_smooth=abs(poly.normal.z)<.42
    return fillet(link(name,cache[k],p,rot),bevel)
def bar(a,b,r,m,top=None,n=12,bevel=.0,name='Rod'):
    a,b=uv(a),uv(b);d=b-a
    if d.length<1.e-5:return None
    return disc((a+b)*.5,r,d.length,m,top,bevel,n,d.to_track_quat('Z','Y'),name)
def path(pts,m,r,cyclic=False,name='Filament',w=None,smooth=False,sides=2,detail=4,caps=True):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=detail;data.bevel_resolution=sides;data.bevel_depth=r
    data.use_fill_caps=caps;data.materials.append(m);data.twist_smooth=6
    add_path(data,pts,cyclic,w,smooth)
    return link(name,data)
def add_path(data,pts,loop=False,w=None,smooth=False):
    sp=data.splines.new('BEZIER' if smooth else 'POLY')
    sp.use_cyclic_u=loop
    knots=sp.bezier_points if smooth else sp.points
    knots.add(len(pts)-1)
    for j,v in enumerate(pts):
        k=knots[j]
        if smooth:
            k.co=uv(v);k.handle_left_type='AUTO';k.handle_right_type='AUTO'
        else:k.co=(*uv(v),1.)
        if w is not None:k.radius=max(.0001,float(w[j].real))
    return sp
def ring(p,r,m,width=.03,n=80,axis=None,start=0.,end=tau,name='Orbit'):
    p=uv(p)
    closed=end-start>=tau-.0001
    if axis is None:x,y=X0,Y
    else:x,y=axis
    pts=[p+r*(x*cos(t)+y*sin(t)) for t in np.linspace(start,end,n,endpoint=not closed)]
    return path(pts,m,width,closed,name,sides=2)
def plate(xy,z,h,m,bevel=0.,name="Terrace",drift=(0,0),tilt=(0,0),seg=3):
    pts=[twin(p)for p in xy]
    n=len(pts)
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts.reverse()
    ax=sum(x for x,y in pts)/n;ay=sum(y for x,y in pts)/n
    verts=[(x,y,z-h) for x,y in pts]+[(x+drift[0],y+drift[1],z+(x-ax)*tilt[0]+(y-ay)*tilt[1]) for x,y in pts]
    faces=[list(reversed(range(n))),list(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n))
    return mesh(name,verts,faces,m,bevel=bevel,seg=seg)
def text3(p,string,size,m,rot=None,depth=.006,name='Inlay'):
    t=bpy.data.curves.new(name,'FONT');t.body=string;t.align_x='CENTER';t.align_y='CENTER';t.size=size;t.extrude=depth;t.materials.append(m)
    return link(name,t,p,rot)
def star(p,r,m,angle=.0,h=.017,n=4,inner=.256,name='Spark',axes=None):
    a,b=(X0,Y) if axes is None else axes
    z=a.cross(b).normalized()
    pts=[uv(p)+(a*cos(k*pi/n+angle)+b*sin(k*pi/n+angle))*r*(1 if k%2==0 else inner)for k in range(n*2)]
    verts=pts+[uv(p)+z*h,uv(p)-z*h*.4];N=n*2
    faces=[f for j in range(N) for f in [(N,j,(j+1)%N),(N+1,(j+1)%N,j)]]
    return mesh(name,verts,faces,m)
def tiltaxis(turn=0):
    elevation=90. # mount the freestanding charms lying flat, legible overhead
    turn=rad(turn);a,b=cos(turn),sin(turn)
    x=V((a,-b,0))
    y=V((b*sin(rad(elevation)),a*sin(rad(elevation)),cos(rad(elevation))))
    return x,y
def cloud(x,y,rx,ry,n=9,angle=0.,jitter=.22):
    pts=[]
    for i in range(n):
        a=tau*(i+U(-.16,.16))/n
        r=U(1.-jitter,1.+jitter)
        u,v=rx*r*cos(a),ry*r*sin(a)
        pts.append((x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)))
    return pts
def scene(name,*,look='AgX - Medium High Contrast',ev=0.,sky='c5dafa',amb=.45,view='AgX'):
    global cam,pitch
    # One undistorted play plane for ALL ten concepts. The orthographic lens
    # spans exactly 24 x 13.5 arena units. Portrait geometry turns with it.
    width,pitch=24.,90.
    SC.name=name
    group('00   Camera & studio')
    c=bpy.data.cameras.new('Arena camera')
    c.type='ORTHO';c.ortho_scale=width;c.clip_start=.02;c.clip_end=500
    cam=SC.camera=link('Orthographic • top',c,(0.,0.,52.),(0.,0.,0.))
    SC.view_settings.view_transform=view
    if look:SC.view_settings.look=look
    SC.view_settings.exposure=ev
    world=SC.world=bpy.data.worlds.new(name+' / air')
    if not world.node_tree:world.use_nodes=True
    bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=rgb(sky);bg.inputs[1].default_value=amb
    return cam
def lamp(pos,c,energy,w,h=None,at=(0,0,0),name="Softbox",kind='AREA',shape=None):
    data=bpy.data.lights.new(name,kind);data.color=rgb(c)[:3];data.energy=energy
    if kind=='AREA':
        data.shape=shape or ('DISK' if h is None else 'RECTANGLE')
        data.size=w
        if h is not None:data.size_y=h
    elif kind=='POINT':data.shadow_soft_size=w
    elif kind=='SUN':data.angle=w
    return link(name,data,pos,(V(at)-V(pos)).to_track_quat('-Z','Y'))
def bulb(p,c,e,r=.3,name='Glimmer'):return lamp(p,c,e,r,kind="POINT",name=name)
def sun(p,c,e,spread=.17):return lamp(p,c,e,spread,name="Sun",kind="SUN")
def glassroom(power=1.):
    g=SC.world.node_tree;bg=g.nodes['Background']
    tex=node(g,'ShaderNodeTexCoord',-1030,180)
    sep=node(g,'ShaderNodeSeparateXYZ',-809,160);wire(g,tex.outputs['Generated'],sep.inputs[0])
    value=node(g,'ShaderNodeMath',-629,202);value.operation='MULTIPLY_ADD'
    value.inputs[1].default_value=.5;value.inputs[2].default_value=.5
    wire(g,sep.outputs[2],value.inputs[0])
    stops=[(0.,'576285'),(.2,'657eb2'),(.337,'172641'),(.37,(1.38,1.42,1.69)),(.408,(1.66,1.41,1.36)),(.42,'567783'),
        (.47,'283754'),(.505,'b9ddf6'),(.543,'1f3453'),(.61,'243653'),(.652,'96b3ce'),(.69,'eeeaff'),(.752,'5a83aa'),(1.,'bcbdde')]
    ramp=hues(g,stops,-406,197);wire(g,value.outputs[0],ramp.inputs[0]);wire(g,ramp.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=power
def lens(threshold=2.,factor=.33,size=.5,streaks=False):
    tree=bpy.data.node_groups.new("Lens",'CompositorNodeTree')
    SC.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    inp=node(tree,'CompositorNodeRLayers',-545,169)
    out=node(tree,'NodeGroupOutput',421,169)
    src=inp.outputs['Image']
    for n,kind in enumerate(['Fog Glow']+(['Streaks'] if streaks else [])):
        flare=node(tree,'CompositorNodeGlare',-251+n*259,169)
        for k,v in [('Type',kind),('Quality','High'),('Threshold',threshold*(1.+1.8*n)),
                    ('Smoothness',.14),('Strength',factor*(1.-.692*n)),('Size',size)]:
            flare.inputs[k].default_value=v
        if n:
            flare.inputs['Fade'].default_value=.81;flare.inputs['Streaks Angle'].default_value=.17
            flare.inputs['Color Modulation'].default_value=.065
        wire(tree,src,flare.inputs['Image']);src=flare.outputs[0]
    wire(tree,src,out.inputs[0])
