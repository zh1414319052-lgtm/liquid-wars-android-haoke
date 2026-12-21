# SPDX-License-Identifier: GPL-3.0-or-later
"""Make light selection cards and small monochrome overview textures."""
from catalogue import *
from PIL import Image,ImageFilter
import numpy as np
import shutil
def card(row):
 n=row['id'];tag=row['tag']
 path=OUT/tag/'reference-full.png' if n!=2 else A.parent/'fjord/build/reference-full.png'
 dest=GAME/'cards';dest.mkdir(exist_ok=True)
 with Image.open(path) as im:
  # Centre square pixels without deforming the 20:9 orthographic image.
  w,h=im.size;a=int(w*.078)
  im=im.crop((a,0,w-a,h)).convert('RGB')
  # Full-width, unlabelled chart under the tactical overlay. Stream on demand.
  (GAME/'charts').mkdir(exist_ok=True)
  im.resize((930,496),Image.Resampling.LANCZOS).save(GAME/'charts'/(tag+'.webp'),quality=79)
  im=im.resize((420,224),Image.Resampling.LANCZOS)
  im=im.filter(ImageFilter.UnsharpMask(radius=.95,percent=72,threshold=4))
  im.save(dest/(tag+'.webp'),quality=88)
  for sub in ('cards','charts'):
   (GAME/sub/(tag+'.webp.import')).write_text('[remap]\n\nimporter="keep"\n')
 if n!=2:
  field=np.array(Image.open(OUT/tag/'pass.png')).astype('uint8')
  floor=np.array([21,41,55],dtype='f');cap=np.array([72,101,117],dtype='f')
  Image.fromarray(np.where(field[...,None],floor,cap).astype('uint8')).resize((240,144),Image.Resampling.LANCZOS).save(dest/(tag+'m.png'))
if __name__=='__main__':
 for row in ALL.values():card(row)
 print('59 cards, 59 charts and 58 field outlines')
