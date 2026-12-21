# SPDX-License-Identifier: GPL-3.0-or-later
"""Capture the nine softboxes on the ten finishes used by the 23 charms.
Black and white references split the specular return from the tinted component.
The shader blends between both ends of the curve in scene-linear light."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cargo import *
def capture():
 out=OUTPUT/'studio';out.mkdir(exist_ok=True)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 lights=studio(scene)
 mats=materials()
 lens=bpy.data.cameras.new('Light meter')
 cam=bpy.data.objects.new('Light meter',lens);scene.collection.objects.link(cam)
 lens.type='ORTHO';lens.ortho_scale=6.4;lens.clip_end=275
 pitch=radians(77.)
 axis=V((0,-cos(pitch),sin(pitch)))
 q=(-axis).to_track_quat('-Z','Y')
 cam.rotation_euler=q.to_euler();cam.location=axis*135
 scene.camera=cam
 for lamp,where in lights:
  lamp.location=q@where;lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
 scene.render.engine='CYCLES';scene.cycles.samples=28;scene.cycles.use_denoising=True;scene.cycles.max_bounces=3
 size=320
 scene.render.resolution_x=size;scene.render.resolution_y=size;scene.render.resolution_percentage=100
 scene.render.film_transparent=True
 scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA'
 scene.render.image_settings.color_depth='16'
 b=Bench()
 b.pearl((0,0,0),3.,M('ffffff'),144,94)
 o=b.object(scene.collection,'Test sphere',mats,(0,0,0),ambient=False)
 dst=np.ones((size*4,size*5,4),np.float32)
 for k,mat in enumerate(mats):
  o.data.materials[0]=mat
  for endpoint in range(2):
   tint=o.data.color_attributes['Champleve']
   colors=np.full((len(tint.data),4),float(endpoint),np.float32);colors[:,3]=1.
   tint.data.foreach_set('color',colors.ravel());o.data.update()
   image=out/('sample-%02d-%d.exr'%(k,endpoint))
   scene.render.filepath=str(image)
   bpy.ops.render.render(write_still=True)
   raw=bpy.data.images.load(str(image))
   frame=np.zeros((size,size,4),np.float32);raw.pixels.foreach_get(frame.ravel())
   bpy.data.images.remove(raw)
   # Preserve small, bright boxes without clipping the gold reflections.
   signal=np.clip(frame[:,:,:3],.0,120.)
   y=(3-2*endpoint-k//5)*size;x=(k%5)*size
   dst[y:y+size,x:x+size,:3]=np.sqrt(signal/(1.+signal))
   print('Captured',k,endpoint,'centre',frame[size//2,size//2].tolist(),flush=True)
 result=bpy.data.images.new('Silk and gold',width=size*5,height=size*4,alpha=False,float_buffer=True)
 result.colorspace_settings.name='Non-Color'
 result.pixels.foreach_set(dst.ravel());result.update()
 result.filepath_raw=str(GFX/'lustre.png');result.file_format='PNG';result.save()
if __name__=='__main__':capture()
