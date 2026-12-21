# SPDX-License-Identifier: GPL-3.0-or-later
"""Photograph the actual silhouettes fitted in the local reliefs.
Usage: blender -b --factory-startup --python-exit-code 1 --python tokens.py -- 01-50"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roster import *
import bpy
import coil,insignia
def run(rows):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene
 ax=coil.study()
 coil.setup(sc,21)
 lens=ax.scene('Local hardware',ev=-.1,amb=.78,sky='9bb9e1',look='AgX - Medium High Contrast')
 lens.location=(0,0,206.)
 lens.data.ortho_scale=40.4
 ax.lamp((-31,22,53),'ffddac',20450.,34,48)
 ax.lamp((29,-21,24),'6f9dff',9950.,37,12)
 ax.lamp((12,22,14),'fff4da',7420.,22,4)
 ax.lamp((0,-11,57),'cadcee',6430.,14,47)
 sc.render.film_transparent=True
 sc.render.resolution_x=sc.render.resolution_y=208
 sc.render.image_settings.color_mode='RGBA'
 folder=GFX/'tools'
 folder.mkdir(exist_ok=True)
 bodies=[]
 materials=insignia.materials()
 for r in rows:
  tag=r['tag']
  group=ax.group(tag+'  '+r['kit'])
  if r['num']==50:
   src=SCENES/(tag+'_'+r['name']+'.blend')
   with bpy.data.libraries.load(str(src),link=False) as (pool,drawer):
    drawer.objects=['Charm0']
   body=drawer.objects[0]
   group.objects.link(body)
  else:
   body=insignia.make(r['num'],.85).object(group,tag+' '+r['tool'],materials,(0,0,0),False)
  body.name=tag+'  '+r['tool']
  body.location=(0,0,0)
  bpy.context.view_layer.update()
  span=max(body.dimensions.x,body.dimensions.y)
  lens.data.ortho_scale=span*1.077
  sc.render.filepath=str(folder/f'{tag}.png')
  bpy.ops.render.render(write_still=True)
  print('TOKEN',tag,r['kit'],round(span,1),flush=True)
  bodies.append(body)
  body.hide_render=True
 if len(bodies)==50:
  for i,o in enumerate(bodies):
   o.location=((i%10-4.5)*46.,(2-i//10)*46.,0)
   o.hide_render=False
  lens.data.ortho_scale=460.
  sc.render.resolution_x=3200;sc.render.resolution_y=1600
  sc.render.filepath='//charms.png'
  bpy.context.preferences.filepaths.save_version=0
  for ob in sc.objects:
   if ob.type=='LIGHT':
    ob.location*=8.
    ob.data.energy*=64.;ob.data.size*=8.;ob.data.size_y*=8.
  bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/'地图专属道具_50.blend'),compress=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]if '--' in sys.argv else []
 run(list(selected(args)))
