# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender CLI. Render each gameplay Relic mesh on transparent film.
The source scenes are opened with scripts disabled and never written.
"""
from pathlib import Path
import sys,math
import bpy,bmesh
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from catalogue import GAME,SOURCE,chosen
icons=GAME/'relics'
icons.mkdir(parents=True,exist_ok=True)
def render(row):
    t=row['tag'];n=row['id']
    path=next(SOURCE.glob(t+'_*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    mesh=bpy.data.objects['Relic']
    # The field pickup includes a flat locating hoop. Keep the object
    # silhouette and remove only the separate hoop on the tiny HUD portrait.
    bm=bmesh.new()
    bm.from_mesh(mesh.data)
    def marker(v):
        return -7.2<v.co.z<-4.8 and 16.92<math.hypot(v.co.x,v.co.y)<19.4
    outline=[face for face in bm.faces if all(marker(v) for v in face.verts)]
    assert 116<=len(outline)<=124,(n,len(outline))
    bmesh.ops.delete(bm,geom=outline,context='FACES')
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
    for part in scene.objects:
        if part.type=='MESH' and part!=mesh:part.hide_render=True
    camera=scene.camera
    # Per-object framing in projected camera coordinates, no sprite warping.
    pitch={1:24,4:53,7:34,9:64,10:52,12:20,13:48,17:70,20:65,21:63,24:49,
           26:56,27:29,29:63,30:60,35:69,38:19,41:67,47:68,48:69,51:25,
           52:54,55:44,57:30,59:51}.get(n,42)
    yaw={1:-22,7:29,10:26,12:38,13:6,17:31,20:-25,21:21,22:30,26:8,30:35,
         35:-34,38:45,47:48,50:-15,51:22,54:35,57:42,59:13}.get(n,-28)
    elevation=math.radians(pitch)
    angle=math.radians(yaw)
    dir=Vector((math.sin(angle)*math.cos(elevation),-math.cos(angle)*math.cos(elevation),math.sin(elevation)))
    rotation=(-dir).to_track_quat('-Z','Y')
    view=rotation.inverted()
    basis=[view@(mesh.matrix_world@v.co) for v in mesh.data.vertices]
    low=Vector(tuple(min(v[k] for v in basis)for k in range(3)))
    high=Vector(tuple(max(v[k] for v in basis)for k in range(3)))
    origin=rotation@((low+high)*.5)
    camera.location=origin+dir*145.
    camera.rotation_euler=rotation.to_euler()
    camera.data.ortho_scale=max((high-low)[0],(high-low)[1])*1.13
    camera.data.clip_end=500.
    scene.render.film_transparent=True
    scene.render.image_settings.color_mode='RGBA'
    scene.cycles.samples=18
    scene.cycles.use_denoising=True
    scene.render.resolution_x=192
    scene.render.resolution_y=192
    scene.render.resolution_percentage=100
    scene.view_settings.exposure=.26
    for part in scene.objects:
        if part.type=='LIGHT':
            part.data.energy=2.65
            part.data.angle=math.radians(15)
    rim=bpy.data.lights.new('Brass edge','AREA')
    rim.energy=11300.;rim.color=(1.,.76,.34);rim.size=32.
    lamp=bpy.data.objects.new('Relic edge',rim)
    scene.collection.objects.link(lamp)
    lamp.location=origin+rotation@Vector((23.,36.,-4.))
    lamp.rotation_euler=(origin-lamp.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(icons/(t+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Relic portrait',t,row['name'],len(mesh.data.vertices),flush=True)
if __name__=='__main__':
    for row in chosen(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []):render(row)
