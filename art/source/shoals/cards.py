# SPDX-License-Identifier: GPL-3.0-or-later
"""Pack the preview and radar straight from the scene camera and physics mask."""
from roster import *
from PIL import Image
import numpy as np
for row in selected():
 tag=row['tag'];folder=OUTPUT/tag
 p=Image.open(folder/'reference-full.png').convert('RGB')
 (GFX/'cards').mkdir(exist_ok=True)
 p.resize((540,243),Image.Resampling.LANCZOS).save(GFX/'cards'/(tag+'.webp'),quality=91)
 (GFX/'radar').mkdir(exist_ok=True)
 raw=(RULES/('bay'+tag+'.bin')).read_bytes()
 cells=row['width']**2*3//5
 mask=np.unpackbits(np.frombuffer(raw[512:512+cells//8],np.uint8),bitorder='little').reshape((-1,row['width']))
 Image.fromarray(255-mask*255).resize((400,240),Image.Resampling.LANCZOS).save(GFX/'radar'/(tag+'.png'))
